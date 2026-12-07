"use client";

import React, { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import { Skeleton } from "@/components/ui";

export function ProtectedRoute({
  children,
  requireAdmin = false,
}: {
  children: React.ReactNode;
  requireAdmin?: boolean;
}) {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    } else if (!loading && requireAdmin && user?.role !== "platform_admin") {
      router.replace("/dashboard");
    }
  }, [user, loading, requireAdmin, router]);

  if (loading || !user) {
    return (
      <div className="min-h-screen bg-[#F8F9FC] dark:bg-slate-950 p-8 space-y-4">
        <Skeleton className="h-12 w-64" />
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Skeleton className="h-36" />
          <Skeleton className="h-36" />
          <Skeleton className="h-36" />
        </div>
        <Skeleton className="h-64" />
      </div>
    );
  }

  if (requireAdmin && user.role !== "platform_admin") {
    return null;
  }

  return <>{children}</>;
}
