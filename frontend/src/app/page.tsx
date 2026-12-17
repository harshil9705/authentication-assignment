import { redirect } from "next/navigation";

// proxy.ts sends visitors without a session from /dashboard on to /login.
export default function HomePage() {
  redirect("/dashboard");
}
