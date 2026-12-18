
import { registerOTel } from "@vercel/otel";

export function register() {
  registerOTel({
    serviceName: "agenda_rest_api-frontend",
  });
}
