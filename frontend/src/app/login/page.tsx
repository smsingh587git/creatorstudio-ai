"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { useMutation } from "@tanstack/react-query";
import { Lock, Sparkles } from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  fetchCurrentUser,
  fetchWorkspaces,
  loginUser,
} from "@/lib/api-client";
import { useStudioStore } from "@/stores/studio-store";

export default function LoginPage() {
  const router = useRouter();
  const setSession = useStudioStore((s) => s.setSession);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const mutation = useMutation({
    mutationFn: async () => {
      const tokenRes = await loginUser({ email: email.trim(), password });
      const [user, workspaces] = await Promise.all([
        fetchCurrentUser(tokenRes.access_token),
        fetchWorkspaces(tokenRes.access_token),
      ]);
      const defaultWs =
        workspaces.find((w) => w.id === tokenRes.default_workspace_id) ??
        workspaces[0] ??
        null;
      setSession(
        tokenRes.access_token,
        user,
        defaultWs?.id ?? null,
        defaultWs?.name ?? "Personal Studio",
      );
    },
    onSuccess: () => {
      router.push("/");
    },
    onError: (err: Error) => {
      setErrorMessage(err.message);
    },
  });

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    setErrorMessage(null);
    mutation.mutate();
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-4">
      <Card className="w-full max-w-md border-border bg-[#0f1018]">
        <CardHeader className="space-y-3 text-center">
          <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-xl bg-primary/20 text-primary ring-1 ring-primary/40">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <CardTitle className="text-xl">Sign in to CreatorStudio AI</CardTitle>
            <CardDescription className="mt-1">
              Access your isolated creative workspaces, projects, and assets.
            </CardDescription>
          </div>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-muted-foreground">
                Email
              </label>
              <Input
                type="email"
                required
                placeholder="you@studio.dev"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-medium text-muted-foreground">
                Password
              </label>
              <Input
                type="password"
                required
                placeholder="Enter your password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>

            {errorMessage && (
              <div className="rounded-lg border border-destructive/40 bg-destructive/10 px-3 py-2 text-xs text-red-300">
                {errorMessage}
              </div>
            )}

            <Button
              type="submit"
              className="w-full"
              disabled={mutation.isPending}
            >
              <Lock className="h-4 w-4" />
              {mutation.isPending ? "Signing in..." : "Sign In"}
            </Button>

            <p className="text-center text-xs text-muted-foreground">
              New to CreatorStudio AI?{" "}
              <Link
                href="/register"
                className="font-medium text-primary hover:underline"
              >
                Create an account
              </Link>
            </p>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
