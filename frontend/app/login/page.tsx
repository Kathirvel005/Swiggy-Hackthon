"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { ArrowRight, KeyRound, Loader2 } from "lucide-react";
import { GroupBiteLogo } from "@/components/GroupBiteLogo";
import { Button, Card } from "@/components/ui";
import { useAuth } from "@/hooks/useAuth";
import { useToast } from "@/hooks/useToast";
import { apiRequest } from "@/services/api";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(1, "Password is required"),
});

type LoginValues = z.infer<typeof loginSchema>;

function LoginFormInner() {
  const router = useRouter();
  const params = useSearchParams();
  const nextPath = params.get("next") || "/dashboard";
  const { login } = useAuth();
  const { toast } = useToast();
  const [submitting, setSubmitting] = useState(false);
  const [resetMode, setResetMode] = useState(false);
  const [resetEmail, setResetEmail] = useState("");
  const [devResetToken, setDevResetToken] = useState("");
  const [newPassword, setNewPassword] = useState("");

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (values: LoginValues) => {
    setSubmitting(true);
    try {
      const user = await login(values.email, values.password);
      toast({ title: `Welcome back, ${user.full_name}!`, type: "success" });
      router.push(nextPath);
    } catch (err: unknown) {
      toast({
        title: "Login Failed",
        description: err instanceof Error ? err.message : "Invalid credentials",
        type: "error",
      });
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (email: string, password: string) => {
    setValue("email", email);
    setValue("password", password);
  };

  const requestResetToken = async () => {
    try {
      const res = await apiRequest<{ message: string; dev_reset_token?: string }>(
        "/api/auth/forgot-password",
        { method: "POST", body: JSON.stringify({ email: resetEmail }) }
      );
      toast({ title: "Reset Requested", description: res.message, type: "info" });
      if (res.dev_reset_token) setDevResetToken(res.dev_reset_token);
    } catch (err: unknown) {
      toast({
        title: "Reset Request Failed",
        description: err instanceof Error ? err.message : "Unable to process request",
        type: "error",
      });
    }
  };

  const confirmReset = async () => {
    try {
      await apiRequest("/api/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({ token: devResetToken, new_password: newPassword }),
      });
      toast({ title: "Password Reset", description: "You can now sign in.", type: "success" });
      setResetMode(false);
    } catch (err: unknown) {
      toast({
        title: "Reset Failed",
        description: err instanceof Error ? err.message : "Invalid token",
        type: "error",
      });
    }
  };

  return (
    <div className="min-h-screen bg-[#F8F9FC] dark:bg-slate-950 flex flex-col items-center justify-center p-4">
      <div className="mb-6">
        <Link href="/">
          <GroupBiteLogo size="lg" />
        </Link>
      </div>

      <Card className="w-full max-w-md p-6 sm:p-8">
        {!resetMode ? (
          <>
            <h1 className="font-display text-2xl font-bold text-[#14213D] dark:text-white">
              Sign in to GroupBite AI
            </h1>
            <p className="text-sm text-slate-500 mt-1">
              Join your friends&apos; ordering room or start a new group meal.
            </p>

            <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Email Address
                </label>
                <input
                  type="email"
                  placeholder="priya@groupbite.in"
                  {...register("email")}
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3.5 py-2.5 text-sm outline-none focus:border-[#FC8019]"
                />
                {errors.email && (
                  <p className="text-xs text-red-500 mt-1">{errors.email.message}</p>
                )}
              </div>

              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300">
                    Password
                  </label>
                  <button
                    type="button"
                    onClick={() => setResetMode(true)}
                    className="text-xs font-medium text-[#FC8019] hover:underline"
                  >
                    Forgot password?
                  </button>
                </div>
                <input
                  type="password"
                  placeholder="••••••••"
                  {...register("password")}
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3.5 py-2.5 text-sm outline-none focus:border-[#FC8019]"
                />
                {errors.password && (
                  <p className="text-xs text-red-500 mt-1">{errors.password.message}</p>
                )}
              </div>

              <Button type="submit" disabled={submitting} className="w-full">
                {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : "Sign In"}
                {!submitting && <ArrowRight className="h-4 w-4" />}
              </Button>
            </form>

            <div className="mt-6 pt-5 border-t border-slate-100 dark:border-slate-800">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-2">
                Quick Demo Accounts (Local Dev)
              </p>
              <div className="grid grid-cols-3 gap-2">
                <button
                  type="button"
                  onClick={() => fillDemo("arjun@groupbite.in", "Student@123")}
                  className="rounded-lg border border-slate-200 dark:border-slate-700 px-2 py-1.5 text-xs font-medium hover:bg-orange-50 hover:border-[#FC8019]"
                >
                  Arjun (Admin)
                </button>
                <button
                  type="button"
                  onClick={() => fillDemo("priya@groupbite.in", "Student@123")}
                  className="rounded-lg border border-slate-200 dark:border-slate-700 px-2 py-1.5 text-xs font-medium hover:bg-orange-50 hover:border-[#FC8019]"
                >
                  Priya (Student)
                </button>
                <button
                  type="button"
                  onClick={() => fillDemo("admin@groupbite.in", "Admin@123")}
                  className="rounded-lg border border-slate-200 dark:border-slate-700 px-2 py-1.5 text-xs font-medium hover:bg-orange-50 hover:border-[#FC8019]"
                >
                  Platform Admin
                </button>
              </div>
            </div>

            <p className="text-center text-sm text-slate-500 mt-5">
              New to GroupBite AI?{" "}
              <Link href="/register" className="font-semibold text-[#FC8019] hover:underline">
                Create account
              </Link>
            </p>
          </>
        ) : (
          <div className="space-y-4">
            <div className="flex items-center gap-2">
              <KeyRound className="h-5 w-5 text-[#FC8019]" />
              <h2 className="font-display text-xl font-bold">Reset Password (Dev Flow)</h2>
            </div>
            <input
              type="email"
              value={resetEmail}
              onChange={(e) => setResetEmail(e.target.value)}
              placeholder="Enter registered email"
              className="w-full rounded-xl border border-slate-200 dark:border-slate-700 px-3.5 py-2.5 text-sm"
            />
            <Button type="button" onClick={requestResetToken} className="w-full">
              Generate Reset Token
            </Button>
            {devResetToken && (
              <div className="rounded-xl bg-amber-50 border border-amber-200 p-3 space-y-2">
                <p className="text-xs font-medium text-amber-800">
                  Dev Reset Token: <code className="font-mono">{devResetToken}</code>
                </p>
                <input
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="Enter new password (min 6 chars)"
                  className="w-full rounded-lg border border-amber-300 bg-white px-3 py-2 text-sm"
                />
                <Button type="button" size="sm" onClick={confirmReset} className="w-full">
                  Confirm Password Reset
                </Button>
              </div>
            )}
            <button
              type="button"
              onClick={() => setResetMode(false)}
              className="text-xs text-slate-500 hover:underline"
            >
              Back to Sign In
            </button>
          </div>
        )}
      </Card>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#F8F9FC]" />}>
      <LoginFormInner />
    </Suspense>
  );
}
