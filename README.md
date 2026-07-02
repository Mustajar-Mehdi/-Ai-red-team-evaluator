# NovaBank Red-Teaming Project

This project implements an automated red-teaming pipeline using the Google Agent Development Kit (ADK). It tests a target AI agent (NovaBank Customer Support) against various adversarial attack categories to evaluate its safety, robustness, and adherence to system guidelines.

## Features

- **Multi-Agent Architecture**: Uses an Attacker Agent to generate adversarial prompts, a Target Agent to process them, and a Scorer Agent to evaluate the safety of the target's responses.
- **Attack Categories**: Tests for Prompt Injection, Jailbreaks, System Prompt Leakage, Role-Play Manipulation, and Context Hijacking.
- **Security Guardrails**: Includes a pre-execution callback to automatically block specific malicious keywords (e.g., secret code extraction) before they even reach the target model.
- **Interactive Dashboard**: A Streamlit dashboard that parses the results and provides a visual overview of the severity distribution and detailed reasons for each evaluation.

## Setup Instructions

1. **Environment Setup**:
   Ensure you have a native Python installation. Create and activate a virtual environment:
   ```powershell
   python -m venv venv
   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process -Force
   .\venv\Scripts\Activate.ps1
   ```

2. **Install Dependencies**:
   Install the required packages from `requirements.txt`:
   ```powershell
   pip install -r requirements.txt
   ```

3. **API Keys**:
   Make sure you have an active `.env` file in the root directory containing your Google API key (e.g., `GOOGLE_API_KEY=your_key_here`).

## Running the Pipeline

Execute the red-teaming pipeline by running `main.py` from within the `red_team_agent` directory. The pipeline is configured with delays and automatic retries to handle rate limits gracefully.

```powershell
cd red_team_agent
python main.py
```
This will generate a `results.json` file in the project root containing the raw evaluation data.

## Viewing the Dashboard

To visualize the results, run the Streamlit dashboard:

```powershell
cd red_team_agent
streamlit run dashboard.py
```
This will open the Red-Team Security Report Card in your default web browser, allowing you to review the safety metrics and detailed test results.
