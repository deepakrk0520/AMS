# AiBudgetAlmostSpent: the agents have used more than 80 % of today's budget

## Symptoms

The alert `AiBudgetAlmostSpent` fires: `ams_ai_spent_today_usd` is close to `ams_ai_daily_budget_usd`. At 100 % the
agents stop until midnight UTC. New incidents then wait without an analysis. AMS itself and the shop go on working.

## Checks

1. Were there more incidents than usual? Look at the list of incidents of today. An alert that comes and goes opens
   a new incident each time.
2. Which incidents were expensive? `GET /api/v1/usage` of the AI backend shows the ten most expensive ones.
3. Which agent uses the most tokens? See the dashboard "AMS AI Costs" in Grafana.
4. Was the model or the reasoning effort changed? A stronger model costs several times as much.

## Solutions

- Many incidents from one flapping alert: correct the rule in `alerts.yml`, for example with a longer `for`. Risk: LOW.
- The day is really unusual: raise `AI_DAILY_BUDGET_USD` and start the AI backend again. Risk: LOW, but it costs money.
- One agent is too expensive: choose a cheaper model with `AI_MODEL`, and run the evaluation before. Risk: MEDIUM.
