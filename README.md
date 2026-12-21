# Ms. Chantel’s Classroom Corner
Chantel Cleckley • IS211 • Option 2 • Blogging Application

I designed Classroom Corner as a place where families can read about learning through play. A ramp experiment, for example, gives families a question to explore at home. The homepage shows published posts from newest to oldest. Select a title for a permanent link or a category to see related activities. The three classroom examples are demonstration content.

Flask handles requests and renders a Jinja template. A teacher signs in at /login and arrives at /dashboard. The dashboard lists only that teacher’s work. New post lets the author choose a category or create one by typing a name. A new category takes precedence over the dropdown. Publish makes a post visible to everyone. Save draft keeps it private. Unpublish hides an existing post without changing its address. Editing preserves its visibility. Delete permanently removes it after confirmation.

## Run on a Mac with VS Code

1. Double-click the ZIP in Finder. In VS Code choose File → Open Folder and select ClassroomCorner. You should see app.py directly in the Explorer.
2. Choose Terminal → New Terminal. Run each line below. Use Python 3.10 or newer (tested with 3.12). If your version is older, install Python 3.12 from https://www.python.org/downloads/ and use python3.12 in place of python3 below.

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

3. Leave the terminal running and open http://127.0.0.1:5000/ in your browser. If port 5000 is busy, run `PORT=5001 python app.py` and open http://127.0.0.1:5001/ instead.
4. Click Teacher login. Use either local demo account below. To select the same environment in VS Code, press Command + Shift + P, choose Python: Select Interpreter and select .venv/bin/python with the Python extension installed.
5. Stop with Control + C. In a new terminal, repeat only the activation and launch commands. To test, activate the environment and run `python test_blog.py`. Tests use a separate temporary database.

| Username | Local password |
| --- | --- |
| chantel | Blocks!211 |
| teacher | Paint!211 |

## Database model

SQLite creates instance/blog.sqlite automatically. The users table holds an ID, unique username, display name and password hash. The categories table stores an ID and unique name shared across authors. Each posts row links one author and one category through foreign keys. Both relationships are one-to-many. A post also stores a title, HTML body, publication flag and creation time in UTC. The original date stays with the post when republished. The numeric ID gives each post a stable URL even if the title changes.

The server checks ownership before changing a post and checks a session token on form submissions. Bleach limits HTML to paragraphs, line breaks, bold, italics and unordered lists without attributes. The instance folder contains local data and the session key. Keep it private. A fresh checkout starts with the sample posts. Local changes do not travel with Git.

## Submit with GitHub Desktop

1. In GitHub Desktop choose File → New Repository. Name it IS211_FinalProject. Choose a parent folder such as Documents and leave README initialization unchecked. Create the repository.
2. Choose Repository → Show in Finder. Copy app.py, requirements.txt, README.md, test_blog.py, templates, static and .gitignore from ClassroomCorner into the new repository. Press Command + Shift + . in Finder to show hidden files. Leave out instance, .venv and __pycache__. Keep app.py at the repository root.
3. In Changes, review the files. Enter “Build classroom blog with Flask and SQLite” and click Commit to main. Choose Publish repository. Follow the course visibility rules and ensure your professor has access.
4. Open the repository on GitHub and check that app.py and README.md appear at the top level. Submit the repository URL through your course portal. For a walkthrough, create a draft, publish it, filter by category, edit it, unpublish it and delete it.

## Optional PythonAnywhere hosting

Use demonstration content only. Do not enter student information. The supplied passwords are public. Change both on the server before exposing the app. If starting with a fresh database, repeat the password changes.

1. Upload the ZIP to your home directory using Files. Open a Bash console and run the following commands. Choose a Python version available for both the environment and web app.

```bash
cd ~
unzip ClassroomCorner.zip
cd ClassroomCorner
mkvirtualenv --python=/usr/bin/python3.12 corner
python -m pip install -r requirements.txt
python -m flask --app app password
python -m flask --app app password
```

2. At the first password prompt choose chantel and at the second choose teacher. Give each a different private password. Keep the same instance directory when updating.
3. Under Web, add a web app using Manual configuration and the matching Python version. Set Virtualenv to /home/YOUR_USERNAME/.virtualenvs/corner. Replace YOUR_USERNAME everywhere with your actual account name.
4. Open the WSGI configuration file and replace its example code with the following.

```python
import sys
sys.path.insert(0, "/home/YOUR_USERNAME/ClassroomCorner")
from app import app as application
```

5. Save and reload the web app. Visit the assigned address and check the homepage and both logins. Use the Web tab error log to troubleshoot. Share the live URL for hosting credit only after it works.

[PythonAnywhere Flask setup guide](https://help.pythonanywhere.com/pages/Flask/)
