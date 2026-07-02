# laximotech.ai MongoDB LMS

This version uses a Python API server plus MongoDB.

## Run with local MongoDB

1. Start MongoDB locally.
2. Optional: copy `.env.example` to `.env`.
3. Run:

```powershell
python server.py
```

4. Open:

```text
http://127.0.0.1:5600/index.html
```

## Run with MongoDB Atlas

Create `.env`:

```text
MONGODB_URI=mongodb+srv://USER:PASSWORD@YOUR_CLUSTER.mongodb.net/?retryWrites=true&w=majority
MONGODB_DB=laximotech_lms
HOST=127.0.0.1
PORT=5600
```

Then run:

```powershell
python server.py
```

## Collections

- `courses`
- `users`
- `enrollments`
- `meta`

The server seeds starter data automatically when the collections are empty.

## Working flows

- Student Login
- Enroll in courses
- Open course
- Mark lesson complete
- Track progress, XP, streak, and quests
- Admin Login
- Add courses
- Delete courses
- View students
- Update student progress

## Signup and welcome email

Signup creates a student user in MongoDB with:

- name
- user ID
- email
- password
- role: `student`

If SMTP settings are present in `.env`, the server sends a welcome email immediately.
If SMTP is not configured, the welcome email is saved in the `mail_outbox` collection with status `not_sent_missing_smtp`.

Example SMTP settings:

```text
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_FROM=your-email@gmail.com
```
