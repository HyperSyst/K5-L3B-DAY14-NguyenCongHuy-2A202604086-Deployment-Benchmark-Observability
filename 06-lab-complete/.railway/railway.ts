import { defineRailway, preserve, project, redis, service } from "railway/iac";

export default defineRailway((ctx) => {
  const cache = redis("Redis");
  const agent = service("agent", {
    healthcheck: "/health",
    env: {
      AGENT_API_KEY: preserve(),
      ENVIRONMENT: "production",
      REDIS_URL: cache.env.REDIS_URL,
    },
  });

  return project(ctx.projectName ?? "k5-day14-agent", { resources: [agent, cache] });
});
