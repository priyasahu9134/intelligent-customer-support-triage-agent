# Intelligent Customer Support Triage Agent

## Goal

Build a local AI Engineer portfolio demo that turns synthetic e-commerce complaints into reviewed support drafts. Show how an LLM interprets language and selects tools, how Python enforces business rules, and how a human retains the final decision. The system never sends messages, cancels orders, or issues refunds.

For example, CUST001 reports that laptop order ORD001 is three days late and expresses frustration. Expect negative sentiment, high urgency, a verified delayed shipment, routing to Logistics and a draft awaiting approval. The draft should apologize and explain the next step without inventing a delivery date.

## Architecture and workflow

Streamlit calls FastAPI. A small ticket service coordinates LangGraph and SQLAlchemy. LangChain uses ChatGroq with openai/gpt-oss-20b on the Groq free tier. Configure the key and model in the environment. Use Pydantic for API, analysis and tool schemas. Keep the three normal LLM requests separate for strict analysis, tool selection and drafting.

The eight graph nodes share a TypedDict containing the ticket ID and text, analysis, requested tools, verified context, department, escalation reason, draft, human decision, final text and status.

1. **analyze_ticket** extracts nullable customer and order IDs, summary, category, sentiment (positive, neutral or negative), urgency (low through critical) and escalation indicators. Missing required IDs or conflicting issues branch to escalation. General policy questions need no IDs.
2. **request_tools** lets the LLM select actual calls with bind_tools. Allow one correction for missing or invalid required calls.
3. **execute_tools** checks names, argument schemas and IDs against the message before invoking read-only get_customer_details(customer_id), get_order_details(order_id, customer_id) and get_company_policy(category). Verify ownership inside the order query. Validate returned records before drafting.
4. **route_ticket** uses a Python enum and mapping. Delays go to Logistics, refunds to Refunds and Returns, cancellations to Order Management, damage to Returns and Replacements, payments to Payments and general inquiries to Customer Support. Unknown issues, unverified records, missing required policies and unauthorized charges go to Human Support. Unauthorized charges are critical.
5. **generate_response** uses only verified facts and policies. Screen unsupported promises and transaction claims. Invalid drafts branch to escalation. Otherwise persist the draft and PENDING_APPROVAL status.
6. **escalate_ticket** records a reason and ESCALATED status for manual handling, then ends the run.
7. **human_review** pauses with interrupt(). Resume with Command(resume=...) using ticket_id as thread_id. Keep writes outside the replayed interrupt.
8. **finalize_ticket** preserves the original draft and records approval, edited approval or rejection with a reason. Rejected tickets remain for manual handling.

Normal path is 1 → 2 → 3 → 4 → 5 → 7 → 8. Conditional edges from analysis, routing or drafting can end via 6. Use SQLite SqliteSaver in checkpoints.db to resume after restarts. Prevent repeated writes and duplicate decisions.

## Six application tables in support.db

- customers — customer_id, name, email.
- orders — order_id, customer_id, product_name, quantity, total_amount, order_date, order_status, payment_status, delivery_status, expected_delivery_date, delivered_date. One product type per order.
- policies — policy_id, unique category, title, policy_text, eligibility_days.
- tickets — ticket_id, message, nullable verified customer/order/policy references, category, sentiment, urgency, issue_summary, department, status, escalation_reason, created_at, updated_at.
- responses — response_id, unique ticket_id, draft_response, final_response, review_decision, reviewer_name, review_comments, reviewed_at.
- ticket_history — history_id, ticket_id, previous_status, new_status, actor, comments, created_at.

Customers own orders. Tickets have at most one response and many history events. Use Python logging for execution events. Seed 5 customers, 10 orders, 6 policies and 8 demo messages. Include fictional 14-day refund and 7-day damage windows and pre-shipment cancellation review.

## API and UI

- GET /health checks availability.
- POST /tickets saves a NEW ticket and processes it synchronously until paused, escalated or failed.
- GET /tickets filters by status and category.
- GET /tickets/{ticket_id} includes context, response and history.
- POST /tickets/{ticket_id}/review accepts approve, edit_and_approve with text, or reject with a reason. Reject repeated decisions.

Streamlit pages are Submit Ticket (sample selector and results), Review Queue (editable draft and verified context), and Ticket History (filters, original and final text, timeline and escalations).

## Safety and evaluation

Treat ticket text as untrusted. Disallow arbitrary SQL and cross-customer lookups. Use only synthetic data and avoid logging secrets or raw prompts. Bound retries for transient errors, respect provider limits, validate output, roll back failed writes and distinguish FAILED technical runs from business escalations.

Use Pytest with mocked LLMs and temporary databases. Test malformed outputs, missing IDs, ownership, prompt injection, routing, timeouts, rate limits, edits, rejection, duplicate reviews and restart recovery. Keep 20 labeled evaluation messages separate from prompts and demos. Measure category accuracy (target 90%), explicit ID extraction (95%) and sentiment (85%). Require all routing, mandatory escalation and approval tests to pass. Report actual results and sample size.

## Seven phases and approval gates

| Phase | Deliverable and exit check | Hours |
|---|---|---|
| 1 | Python environment, Git, Groq model access, text, strict schema and real tool-call checks | 2–3 |
| 2 | Six SQLAlchemy models, repeatable seeds and verified queries | 3–4 |
| 3 | Structured ticket analysis with validated fields and mocked failures | 3–4 |
| 4 | Three tools, ownership checks and grounded drafts | 4–5 |
| 5 | LangGraph state, nodes, conditional routing and escalation through the review boundary | 5–7 |
| 6 | SQLite checkpoints, human decisions and five FastAPI endpoints, including restart tests | 5–7 |
| 7 | Three Streamlit pages, evaluation, integration tests, README and interview walkthrough | 3–5 |

Estimate 25–35 hours. Explain each phase, demonstrate sample input and output, run tests and stop for explicit approval before starting the next phase. Keep application modules under app/, UI under ui/, datasets under data/ and tests under tests/. Exclude paid services, cloud hosting, authentication, CRM, email, RAG, multiple agents and background infrastructure.
