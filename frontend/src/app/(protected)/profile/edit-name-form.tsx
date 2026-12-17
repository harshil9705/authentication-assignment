"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { Alert, Field, SubmitButton } from "@/components/form";
import { api } from "@/lib/api-client";
import { applyApiError } from "@/lib/form-errors";
import type { User } from "@/lib/types";
import { profileSchema, type ProfileValues } from "@/lib/validation";
import { useAuthStore } from "@/store/auth-store";

export function EditNameForm({ currentName }: { currentName: string }) {
  const setUser = useAuthStore((state) => state.setUser);
  const [result, setResult] = useState<{ kind: "success" | "error"; message: string } | null>(
    null,
  );
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<ProfileValues>({
    resolver: zodResolver(profileSchema),
    defaultValues: { name: currentName },
  });

  const onSubmit = handleSubmit(async ({ name }) => {
    setResult(null);
    try {
      const user = await api<User>("users/me", { method: "PATCH", body: JSON.stringify({ name }) });
      setUser(user);
      setResult({ kind: "success", message: "Your name has been updated." });
    } catch (error) {
      const message = applyApiError(error, setError, { name: "name" });
      if (message) setResult({ kind: "error", message });
    }
  });

  return (
    <form onSubmit={onSubmit} noValidate>
      {result && <Alert kind={result.kind}>{result.message}</Alert>}
      <Field label="Name" autoComplete="name" registration={register("name")} error={errors.name} />
      <SubmitButton loading={isSubmitting} loadingText="Saving…">
        Save
      </SubmitButton>
    </form>
  );
}
