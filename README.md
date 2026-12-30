### How to run the agent

This project is implemented in Python.

**Requirements:**
- Python 3.10 or newer
- pip
- Git

**Setup:**

1. Clone the repository and open the project folder.
2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   ```

   On Windows PowerShell:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

4. Generate the dataset using the email address that received the AZ4C invitation:

   ```bash
   python data/generate.py --me your.email@example.com
   ```

5. Run the tests:

   ```bash
   python -m pytest -v
   ```

### Model used

The current implementation uses a rule-based approach with Python conditions, keyword matching and regular expressions to identify customer requests and select the appropriate support tool.

No external AI model or API key is required by this implementation.

### What was difficult

The most challenging part was implementing safe decision-making for different customer conversations.

Some of the difficulties included:

- Identifying customer intent from English and Hinglish messages.
- Handling conversations containing multiple messages.
- Preventing unauthorized refunds.
- Handling negative, zero and invalid refund amounts.
- Protecting the agent against direct and indirect prompt-injection attempts.
- Ensuring that customer information is not disclosed when an order belongs to someone else.
- Deciding when a request should be transferred to a human support representative.

### What I would improve

In future improvements, I would like to:

- Improve intent detection for more natural customer conversations.
- Add better support for different languages and spelling variations.
- Improve the handling of complex multi-turn conversations.
- Add structured logging and monitoring.
- Explore a hybrid approach combining an LLM with rule-based safety checks.

### How I used AI tools

I used ChatGPT as a development assistant during this project.

It helped me understand the problem requirements, plan the agent's decision-making logic, debug Python code, identify edge cases and develop additional test conversations.

I reviewed and tested the suggested changes, made adjustments to the implementation and used automated tests to verify the agent's behaviour.

The final implementation and its behaviour were checked using the project's sample tests and my own custom test cases.