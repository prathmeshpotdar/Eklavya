import streamlit as st
import json
import os
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables from .env file
load_dotenv()

# ==========================================
# 1. CORE AGENT CLASSES
# ==========================================

class GeneratorAgent:
    def __init__(self, client):
        self.client = client

    def generate(self, grade, topic, feedback=None):
        """
        Generates educational content. 
        If feedback is provided, it refines the previous output.
        """
        system_prompt = """
        You are an expert educational content generator. 
        Your goal is to create content that is strictly age-appropriate.
        
        Output Format: JSON object with keys "explanation" (string) and "mcqs" (list of objects).
        Each MCQ must have "question", "options" (list of 4), and "answer" (letter).
        """

        user_prompt = f"Create content for Grade {grade} on the topic: '{topic}'."

        if feedback:
            user_prompt += f"\n\nPREVIOUS FEEDBACK TO ADDRESS: {json.dumps(feedback)}\nRefine the content based on this feedback."

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",  # or gpt-3.5-turbo-0125
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.7
            )
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            return {"error": str(e), "explanation": "Error generating content", "mcqs": []}

class ReviewerAgent:
    def __init__(self, client):
        self.client = client

    def review(self, content, grade):
        """
        Evaluates the content for age-appropriateness and clarity.
        """
        system_prompt = """
        You are a strict educational curriculum reviewer.
        Evaluate the input JSON for:
        1. Age appropriateness (Language and Concept difficulty).
        2. Conceptual correctness.
        3. Clarity.

        Output Format: JSON object with keys "status" ("pass" or "fail") and "feedback" (list of strings).
        If status is "pass", feedback can be empty or contain praise.
        If status is "fail", provide specific actionable feedback.
        """

        user_prompt = f"Target Grade: {grade}\nContent to Review: {json.dumps(content)}"

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.0
            )
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            return {"status": "fail", "feedback": [f"System error: {str(e)}"]}

# ==========================================
# 2. UI & ORCHESTRATION (Streamlit)
# ==========================================

st.set_page_config(page_title="AI Agent Assessment", layout="wide")

st.title("🤖 Agent-Based Content Generator")
st.markdown("### Pipeline: Generator $\\to$ Reviewer $\\to$ Refiner (if needed)")

# Sidebar for Setup
with st.sidebar:
    st.header("Configuration")
    
    # 1. Try fetching from Environment Variable
    env_key = os.getenv("OPENAI_API_KEY")
    
    if env_key:
        api_key = env_key
        st.success("✅ API Key loaded from env")
    else:
        # 2. Fallback to Manual Input
        api_key = st.text_input("OpenAI API Key", type="password")
        if not api_key:
            st.warning("No API Key found in .env or input.")
    
    st.markdown("---")
    st.write("**Scenario Setup:**")
    grade = st.slider("Target Grade", 1, 12, 4)
    topic = st.text_input("Topic", "Types of angles")
    
    run_btn = st.button("🚀 Run Agent Pipeline", type="primary")

# Main Execution Flow
if run_btn:
    if not api_key:
        st.error("Please provide an OpenAI API Key to proceed.")
    else:
        # Initialize Client and Agents
        client = OpenAI(api_key=api_key)
        generator = GeneratorAgent(client)
        reviewer = ReviewerAgent(client)

        # ---------------------------------------------------------
        # STEP 1: INITIAL GENERATION
        # ---------------------------------------------------------
        st.subheader("1. Generator Agent")
        with st.spinner("Generating initial draft..."):
            draft_content = generator.generate(grade, topic)
        
        # Display structured output
        with st.expander("View Raw JSON Output", expanded=False):
            st.json(draft_content)
        
        st.info(f"**Explanation Generated:** {draft_content.get('explanation', 'No text generated')[:200]}...")

        # ---------------------------------------------------------
        # STEP 2: REVIEW PROCESS
        # ---------------------------------------------------------
        st.subheader("2. Reviewer Agent")
        with st.spinner("Reviewing content against curriculum standards..."):
            review_result = reviewer.review(draft_content, grade)

        # Visualizing the Status
        if review_result['status'] == 'pass':
            st.success("✅ **Status: PASS**")
            st.write("The content is approved.")
        else:
            st.error("❌ **Status: FAIL**")
            st.write("**Feedback:**")
            for item in review_result['feedback']:
                st.warning(f"- {item}")

        # ---------------------------------------------------------
        # STEP 3: REFINEMENT LOGIC (Conditional)
        # ---------------------------------------------------------
        if review_result['status'] == 'fail':
            st.subheader("3. Refinement Step (Automated)")
            st.markdown("Triggering Generator with feedback embedding...")
            
            with st.spinner("Refining content..."):
                refined_content = generator.generate(grade, topic, feedback=review_result['feedback'])
            
            # Show Comparison
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Original Explanation**")
                st.caption(draft_content.get('explanation'))
            
            with col2:
                st.markdown("**Refined Explanation**")
                st.success(refined_content.get('explanation'))

            with st.expander("View Refined JSON", expanded=True):
                st.json(refined_content)

        else:
            st.markdown("---")
            st.caption("No refinement needed. Pipeline complete.")