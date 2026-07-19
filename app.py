from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from database import Database


class ScrollableFrame(ttk.Frame):
    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent)

        self.canvas = tk.Canvas(self, highlightthickness=0)
        scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview,
        )
        self.content = ttk.Frame(self.canvas)

        self.content.bind(
            "<Configure>",
            lambda _event: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            ),
        )

        self.canvas_window = self.canvas.create_window(
            (0, 0),
            window=self.content,
            anchor="nw",
        )
        self.canvas.bind(
            "<Configure>",
            lambda event: self.canvas.itemconfigure(
                self.canvas_window,
                width=event.width,
            ),
        )
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")


class SocialNetworkApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()

        self.title("Mini Social Network")
        self.geometry("820x680")
        self.minsize(720, 560)

        self.database = Database()
        self.current_user: dict | None = None

        self.style = ttk.Style(self)
        self.style.configure("Title.TLabel", font=("Arial", 20, "bold"))
        self.style.configure("Subtitle.TLabel", font=("Arial", 11))
        self.style.configure("PostAuthor.TLabel", font=("Arial", 11, "bold"))

        self.show_welcome_screen()

    def clear_window(self) -> None:
        for widget in self.winfo_children():
            widget.destroy()

    def make_header(
        self,
        title: str,
        back_command: Callable[[], None] | None = None,
    ) -> ttk.Frame:
        header = ttk.Frame(self, padding=(24, 18))
        header.pack(fill="x")

        if back_command:
            ttk.Button(
                header,
                text="Back",
                command=back_command,
            ).pack(side="left")

        ttk.Label(
            header,
            text=title,
            style="Title.TLabel",
        ).pack(side="left", padx=12)

        return header

    def show_welcome_screen(self) -> None:
        self.current_user = None
        self.clear_window()

        container = ttk.Frame(self, padding=40)
        container.pack(fill="both", expand=True)

        ttk.Label(
            container,
            text="Mini Social Network",
            style="Title.TLabel",
        ).pack(pady=(90, 8))

        ttk.Label(
            container,
            text=(
                "A refactored desktop version of an undergraduate "
                "Python project."
            ),
            style="Subtitle.TLabel",
        ).pack(pady=(0, 32))

        ttk.Button(
            container,
            text="Create Account",
            command=self.show_signup_screen,
            width=24,
        ).pack(pady=8)

        ttk.Button(
            container,
            text="Log In",
            command=self.show_login_screen,
            width=24,
        ).pack(pady=8)

    def show_signup_screen(self) -> None:
        self.clear_window()
        self.make_header("Create Account", self.show_welcome_screen)

        form = ttk.Frame(self, padding=24)
        form.pack()

        fields = [
            ("First name", False),
            ("Last name", False),
            ("Username", False),
            ("Password", True),
        ]

        entries: list[ttk.Entry] = []

        for row, (label_text, is_password) in enumerate(fields):
            ttk.Label(form, text=label_text).grid(
                row=row,
                column=0,
                sticky="w",
                padx=8,
                pady=8,
            )
            entry = ttk.Entry(
                form,
                width=34,
                show="*" if is_password else "",
            )
            entry.grid(row=row, column=1, padx=8, pady=8)
            entries.append(entry)

        first_name, last_name, username, password = entries

        def register() -> None:
            try:
                self.database.create_user(
                    first_name.get(),
                    last_name.get(),
                    username.get(),
                    password.get(),
                )
            except ValueError as error:
                messagebox.showerror("Registration Error", str(error))
                return

            messagebox.showinfo(
                "Account Created",
                "Your account was created successfully.",
            )
            self.show_login_screen()

        ttk.Button(
            form,
            text="Register",
            command=register,
        ).grid(row=len(fields), column=0, columnspan=2, pady=18)

    def show_login_screen(self) -> None:
        self.clear_window()
        self.make_header("Log In", self.show_welcome_screen)

        form = ttk.Frame(self, padding=24)
        form.pack()

        ttk.Label(form, text="Username").grid(
            row=0,
            column=0,
            sticky="w",
            padx=8,
            pady=8,
        )
        username = ttk.Entry(form, width=34)
        username.grid(row=0, column=1, padx=8, pady=8)

        ttk.Label(form, text="Password").grid(
            row=1,
            column=0,
            sticky="w",
            padx=8,
            pady=8,
        )
        password = ttk.Entry(form, width=34, show="*")
        password.grid(row=1, column=1, padx=8, pady=8)

        def login() -> None:
            user = self.database.authenticate_user(
                username.get(),
                password.get(),
            )

            if user is None:
                messagebox.showerror(
                    "Login Error",
                    "Username or password is incorrect.",
                )
                return

            self.current_user = user
            self.show_feed_screen()

        ttk.Button(
            form,
            text="Log In",
            command=login,
        ).grid(row=2, column=0, columnspan=2, pady=18)

    def show_feed_screen(self) -> None:
        if self.current_user is None:
            self.show_welcome_screen()
            return

        self.clear_window()

        header = ttk.Frame(self, padding=(18, 12))
        header.pack(fill="x")

        ttk.Label(
            header,
            text=f"Signed in as @{self.current_user['username']}",
            style="PostAuthor.TLabel",
        ).pack(side="left")

        ttk.Button(
            header,
            text="Log Out",
            command=self.show_welcome_screen,
        ).pack(side="right")

        composer = ttk.LabelFrame(
            self,
            text="Create a new post",
            padding=12,
        )
        composer.pack(fill="x", padx=18, pady=(0, 12))

        post_text = tk.Text(composer, height=4, wrap="word")
        post_text.pack(fill="x", expand=True)

        def publish() -> None:
            try:
                self.database.create_post(
                    self.current_user["id"],
                    post_text.get("1.0", "end"),
                )
            except ValueError as error:
                messagebox.showerror("Post Error", str(error))
                return

            self.show_feed_screen()

        ttk.Button(
            composer,
            text="Publish",
            command=publish,
        ).pack(anchor="e", pady=(8, 0))

        feed = ScrollableFrame(self)
        feed.pack(fill="both", expand=True, padx=18, pady=(0, 18))

        posts = self.database.list_posts(self.current_user["id"])

        if not posts:
            ttk.Label(
                feed.content,
                text="No posts yet. Create the first post.",
                padding=24,
            ).pack()
            return

        for post in posts:
            self.render_post(feed.content, post)

    def render_post(self, parent: tk.Misc, post: dict) -> None:
        card = ttk.LabelFrame(
            parent,
            text=f"@{post['username']}",
            padding=12,
        )
        card.pack(fill="x", pady=8)

        if post["repost_of"] and post["original_username"]:
            ttk.Label(
                card,
                text=f"Reposted from @{post['original_username']}",
            ).pack(anchor="w", pady=(0, 6))

        ttk.Label(
            card,
            text=post["content"],
            wraplength=720,
            justify="left",
        ).pack(anchor="w", fill="x")

        ttk.Label(
            card,
            text=post["created_at"].replace("T", " ")[:19] + " UTC",
        ).pack(anchor="w", pady=(8, 8))

        actions = ttk.Frame(card)
        actions.pack(fill="x")

        like_text = "Unlike" if post["liked_by_current_user"] else "Like"

        ttk.Button(
            actions,
            text=f"{like_text} ({post['like_count']})",
            command=lambda post_id=post["id"]: self.toggle_like(post_id),
        ).pack(side="left", padx=(0, 6))

        ttk.Button(
            actions,
            text="Who liked",
            command=lambda post_id=post["id"]: self.show_likes(post_id),
        ).pack(side="left", padx=6)

        ttk.Button(
            actions,
            text=f"Comments ({post['comment_count']})",
            command=lambda post_id=post["id"]: self.show_comments(post_id),
        ).pack(side="left", padx=6)

        ttk.Button(
            actions,
            text="Repost",
            command=lambda post_id=post["id"]: self.repost(post_id),
        ).pack(side="left", padx=6)

        if post["user_id"] == self.current_user["id"]:
            ttk.Button(
                actions,
                text="Delete",
                command=lambda post_id=post["id"]: self.delete_post(post_id),
            ).pack(side="right")

    def toggle_like(self, post_id: int) -> None:
        self.database.toggle_like(self.current_user["id"], post_id)
        self.show_feed_screen()

    def show_likes(self, post_id: int) -> None:
        usernames = self.database.list_likes(post_id)

        if usernames:
            message = "\n".join(f"@{username}" for username in usernames)
        else:
            message = "No likes yet."

        messagebox.showinfo("Likes", message)

    def show_comments(self, post_id: int) -> None:
        window = tk.Toplevel(self)
        window.title("Comments")
        window.geometry("520x440")
        window.transient(self)

        comments_frame = ScrollableFrame(window)
        comments_frame.pack(fill="both", expand=True, padx=12, pady=12)

        comments = self.database.list_comments(post_id)

        if comments:
            for comment in comments:
                container = ttk.Frame(
                    comments_frame.content,
                    padding=8,
                )
                container.pack(fill="x", pady=4)

                ttk.Label(
                    container,
                    text=f"@{comment['username']}",
                    style="PostAuthor.TLabel",
                ).pack(anchor="w")

                ttk.Label(
                    container,
                    text=comment["content"],
                    wraplength=440,
                    justify="left",
                ).pack(anchor="w")
        else:
            ttk.Label(
                comments_frame.content,
                text="No comments yet.",
                padding=16,
            ).pack()

        form = ttk.Frame(window, padding=12)
        form.pack(fill="x")

        comment_entry = ttk.Entry(form)
        comment_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        def submit_comment() -> None:
            try:
                self.database.add_comment(
                    self.current_user["id"],
                    post_id,
                    comment_entry.get(),
                )
            except ValueError as error:
                messagebox.showerror("Comment Error", str(error))
                return

            window.destroy()
            self.show_feed_screen()

        ttk.Button(
            form,
            text="Add Comment",
            command=submit_comment,
        ).pack(side="right")

    def repost(self, post_id: int) -> None:
        self.database.repost(self.current_user["id"], post_id)
        self.show_feed_screen()

    def delete_post(self, post_id: int) -> None:
        confirmed = messagebox.askyesno(
            "Delete Post",
            "Are you sure you want to delete this post?",
        )

        if not confirmed:
            return

        deleted = self.database.delete_post(
            post_id,
            self.current_user["id"],
        )

        if not deleted:
            messagebox.showerror(
                "Delete Error",
                "You can delete only your own posts.",
            )

        self.show_feed_screen()


if __name__ == "__main__":
    app = SocialNetworkApp()
    app.mainloop()
