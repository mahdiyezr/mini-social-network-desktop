# Mini Social Network Desktop App

A desktop social-network application built with Python, Tkinter, and SQLite.

This repository is a **refactored portfolio version of an undergraduate Python project**. The original project used text files and a custom SQL-like command parser. This version keeps the same core idea and features while improving the code structure, data integrity, validation, and security.

## Features

- User registration and login
- Secure password hashing
- Create and view posts
- Like and unlike posts
- View users who liked a post
- Add and view comments
- Repost existing content
- Delete posts created by the logged-in user
- Persistent storage with SQLite
- Automated tests for the data-access layer

## Technologies

- Python
- Tkinter
- SQLite
- Object-oriented programming
- Relational database design
- Password hashing with PBKDF2
- Unit testing with `unittest`

## Project structure

```text
.
├── app.py
├── src/
│   ├── __init__.py
│   └── database.py
├── tests/
│   ├── __init__.py
│   └── test_database.py
├── data/
│   └── .gitkeep
├── requirements.txt
├── .gitignore
└── README.md
```

## Run the application

Python 3.10 or newer is recommended.

```bash
python app.py
```

The SQLite database is created automatically at:

```text
data/social_network.db
```

## Run the tests

```bash
python -m unittest discover -s tests
```

## Portfolio skills demonstrated

- Designing a desktop graphical user interface
- Separating the interface and data-access layers
- Designing relational database tables
- Implementing CRUD operations
- Validating user input
- Managing user sessions
- Implementing likes, comments, and repost relationships
- Writing automated database tests

## Project status

This is an educational desktop application and is not intended to be a production social-media platform.
