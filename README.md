# 🦉 StudyBuddy

An AI study assistant built with Python, Streamlit and Google Gemini.

**Features:** notes summarizer (text or PDF), AI quiz, AI tutor chat, flashcards, study planner with reminders, and a personal dashboard with streaks. Supports English and Hinglish.

## Run it on your computer

1. Install [Python 3.10+](https://www.python.org/downloads/) (tick "Add Python to PATH" on Windows).
2. Download or clone this repo and open a terminal in its folder.
3. Install the libraries:
   ```
   python -m pip install -r requirements.txt
   ```
4. Add your own Gemini API key (free from https://aistudio.google.com/apikey):
   - Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`
   - Replace the text inside the quotes with your key

   Or skip this and paste the key in the app's sidebar each time.
5. Start the app:
   ```
   python -m streamlit run app.py
   ```

## Notes

- Your API key stays on your computer. Never upload `secrets.toml`.
- Accounts and study data are saved in local files (`users.json`, `user_data/`). The sign-in is meant for personal use on your own computer.
- Reminders pop up while the app is open in the browser. Use the planner's calendar export (.ics) for reminders on your phone.
- AI can make mistakes. Double-check important facts.
