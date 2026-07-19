import tempfile
import unittest
from pathlib import Path

from src.database import Database


class DatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"
        self.database = Database(self.db_path)

        self.user_one = self.database.create_user(
            "Sara",
            "Ahmadi",
            "sara",
            "secret1",
        )
        self.user_two = self.database.create_user(
            "Ali",
            "Karimi",
            "ali",
            "secret2",
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_authentication(self) -> None:
        user = self.database.authenticate_user("sara", "secret1")
        self.assertIsNotNone(user)
        self.assertEqual(user["username"], "sara")
        self.assertIsNone(
            self.database.authenticate_user("sara", "wrong-password")
        )

    def test_post_like_comment_and_repost(self) -> None:
        post_id = self.database.create_post(
            self.user_one,
            "My first post",
        )

        liked = self.database.toggle_like(self.user_two, post_id)
        self.assertTrue(liked)

        self.database.add_comment(
            self.user_two,
            post_id,
            "Nice post!",
        )
        repost_id = self.database.repost(self.user_two, post_id)

        posts = self.database.list_posts(self.user_two)
        post_ids = {post["id"] for post in posts}

        self.assertIn(post_id, post_ids)
        self.assertIn(repost_id, post_ids)

        original = next(post for post in posts if post["id"] == post_id)
        self.assertEqual(original["like_count"], 1)
        self.assertEqual(original["comment_count"], 1)
        self.assertTrue(original["liked_by_current_user"])

    def test_user_can_delete_only_own_post(self) -> None:
        post_id = self.database.create_post(
            self.user_one,
            "A removable post",
        )

        self.assertFalse(
            self.database.delete_post(post_id, self.user_two)
        )
        self.assertTrue(
            self.database.delete_post(post_id, self.user_one)
        )


if __name__ == "__main__":
    unittest.main()
