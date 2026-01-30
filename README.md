1. Create the files
Create app.py Copy the code from the previous response and save it as app.py.

Create .env Create a file named .env in the same folder and paste your key inside:

Bash
OPENAI_API_KEY=sk-proj-your-key-here

2. Install Dependencies
Run this command in your terminal to install the necessary libraries:

Bash
pip install streamlit openai python-dotenv

3. Run the App
Execute the following command in your terminal:

Bash
streamlit run app.py
This will automatically open your browser to http://localhost:8501. If it doesn't open, strictly check the terminal output for the URL.
