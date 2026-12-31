from typing import Any

from psycopg_pool import AsyncConnectionPool

from ams_ai.domain import Usage
from ams_ai.ledger import INCIDENT

TODAY = "(now() AT TIME ZONE 'utc')::date"
SUMS = """count(DISTINCT incident_id) FILTER (WHERE incident_id <> '') AS investigations,
    sum(questions)::int AS questions, sum(input_tokens)::bigint AS input_tokens,
    sum(output_tokens)::bigint AS output_tokens, round(sum(cost_usd), 4)::float AS cost_usd"""


class PostgresLedger:
    """Adapter for the port Ledger. Because it is stored, a restart does not give the agents a new budget."""

    def __init__(self, pool: AsyncConnectionPool) -> None:
        self.pool = pool

    async def add(self, agent: str, model: str, usage: Usage) -> None:
        values = [INCIDENT.get(), agent, model, usage.input_tokens, usage.output_tokens, usage.cost_usd]
        async with self.pool.connection() as connection:
            await connection.execute(
                f"""INSERT INTO model_usage AS known VALUES ({TODAY}, %s, %s, %s, 1, %s, %s, %s)
                ON CONFLICT (day, incident_id, agent, model) DO UPDATE SET
                    questions = known.questions + 1,
                    input_tokens = known.input_tokens + excluded.input_tokens,
                    output_tokens = known.output_tokens + excluded.output_tokens,
                    cost_usd = known.cost_usd + excluded.cost_usd""",
                values,
            )

    async def spent_today(self) -> float:
        rows = await self.query(
            f"SELECT coalesce(sum(cost_usd), 0)::float AS spent FROM model_usage WHERE day = {TODAY}"
        )
        return rows[0]["spent"]

    async def report(self) -> dict[str, Any]:
        """The last 30 days."""
        recent = f"FROM model_usage WHERE day > {TODAY} - 30"
        return {
            "days": await self.query(f"SELECT day, {SUMS} {recent} GROUP BY day ORDER BY day DESC"),
            "agents": await self.query(
                f"SELECT agent, model, {SUMS} {recent} GROUP BY agent, model ORDER BY cost_usd DESC"
            ),
            "most_expensive": await self.query(
                f"""SELECT incident_id, {SUMS} {recent} AND incident_id <> ''
                    GROUP BY incident_id ORDER BY cost_usd DESC LIMIT 10"""
            ),
        }

    async def query(self, sql: str) -> list[dict[str, Any]]:
        async with self.pool.connection() as connection:
            return await (await connection.execute(sql)).fetchall()
