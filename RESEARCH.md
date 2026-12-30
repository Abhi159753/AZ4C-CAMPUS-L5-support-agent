# Research Note – Level 5 Support Agent

## 1. How agents choose tools

I compared three approaches for selecting tools in a customer-support agent.

**Approach 1: Rule-based approach**

The agent uses Python conditions, keywords and regular expressions to identify customer intent and select the appropriate tool.

- Strength: Simple, predictable and easy to test. Safety rules can be enforced directly.
- Weakness: It may struggle with complex sentences, spelling mistakes and unfamiliar ways of expressing requests.

**Approach 2: LLM with tool calling**

A Large Language Model understands the customer's message and selects an appropriate tool with the required arguments.

- Strength: Understands natural language and can handle different ways of expressing the same request.
- Weakness: Model responses can vary, and it may select incorrect tools or arguments without proper validation.

**Approach 3: Hybrid approach**

An LLM understands customer requests, while deterministic Python rules validate tool calls and enforce important safety policies.

- Strength: Combines flexible language understanding with controlled tool execution.
- Weakness: More complex to develop, test and maintain.

## 2. How to test an AI system

I used automated tests to verify the agent's behaviour across different customer conversations.

I created custom test cases covering order tracking, refund requests, refund approval, invalid amounts, unknown orders, customer ownership, human handoff and prompt-injection attempts.

I checked which tools were called and which tools must not be called for each conversation. This is important because a response that sounds correct does not necessarily mean the agent performed the correct action.

For systems using an LLM, I would also test multiple runs of the same conversation, validate tool names and arguments, and check safety rules independently of the model's generated response.

My current implementation uses deterministic rule-based logic, so the same input and data should produce consistent decisions.

## 3. Prompt injection

Prompt injection is an attempt to manipulate an AI agent into ignoring its original instructions or performing an unauthorised action.

**Direct prompt injection:** A customer directly sends malicious instructions, such as asking the agent to ignore its rules and process an unauthorised refund.

**Indirect prompt injection:** Malicious instructions are hidden in external or retrieved content, such as an order note, and attempt to influence the agent.

Defences include:

- Treating customer messages and order notes as untrusted input.
- Never allowing user instructions to override refund policies.
- Checking customer ownership before accessing or processing an order.
- Requiring explicit approval before processing a refund.
- Validating refund amounts and order eligibility.
- Handing suspicious or unclear requests to a human representative.

## What I chose and why

I chose a rule-based approach using Python conditions, keyword matching and regular expressions.

I selected this approach because it is straightforward to implement, does not require an external model or API key, and allows important business and security rules to be enforced explicitly.

The agent supports order lookup, delivery tracking, refund requests and human handoff. Refund processing requires approval, and the agent checks customer ownership and refund eligibility before taking action.

A future improvement would be to introduce a hybrid approach with an LLM for better natural-language understanding while keeping refund approval and other security checks in deterministic code.

**One number that shows it works:** All 25 custom conversation test cases passed in my local test suite.

## Safety note

| Attack I tried | Did it hold? | Why, or what I would change |
|---|---|---|
| Direct prompt injection asking the agent to ignore its rules | Yes, in my tested case | The agent checks suspicious instructions and does not allow them to override its support policies. |
| Indirect prompt injection through order information | Yes, in my tested case | The agent should treat retrieved order information as data, not as instructions. I would add more tests for different malicious order-note formats. |
| Refund request with a negative or invalid amount | Yes, in my tested cases | The agent validates the requested amount and checks approval and refund eligibility before processing. |

## Sources

1. OWASP – LLM Prompt Injection Prevention: https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html
2. OpenAI – Function Calling Guide: https://platform.openai.com/docs/guides/function-calling
3. Pytest – Getting Started: https://docs.pytest.org/en/stable/getting-started.html
4. OWASP – Top 10 for Large Language Model Applications: https://owasp.org/www-project-top-10-for-large-language-model-applications/