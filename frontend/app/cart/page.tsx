"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, ShoppingCart } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { Badge, Button, Card, EmptyState, Skeleton } from "@/components/ui";
import { formatINR } from "@/lib/utils";
import { apiRequest } from "@/services/api";
import type { GroupCart, GroupSummary } from "@/types";

export default function CartOverviewPage() {
  const [carts, setCarts] = useState<GroupCart[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiRequest<GroupSummary[]>("/api/groups")
      .then(async (groups) => {
        const openGroups = groups.filter((g) => g.status === "open" || g.status === "locked");
        const fetched = await Promise.all(
          openGroups.map((g) => apiRequest<GroupCart>(`/api/groups/${g.id}/cart`))
        );
        setCarts(fetched);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <ProtectedRoute>
      <AppShell>
        <div className="space-y-6">
          <div>
            <h1 className="font-display text-2xl sm:text-3xl font-bold">Active Group Carts</h1>
            <p className="text-sm text-slate-500 mt-1">
              Review your personal selections and shared group totals across open rooms.
            </p>
          </div>

          {loading ? (
            <Skeleton className="h-56" />
          ) : carts.length === 0 ? (
            <EmptyState
              icon={<ShoppingCart className="h-6 w-6" />}
              title="No active carts right now"
              description="Join or create a group order room to start adding items."
              action={
                <Link href="/groups">
                  <Button>Go to Group Orders</Button>
                </Link>
              }
            />
          ) : (
            <div className="grid md:grid-cols-2 gap-5">
              {carts.map((c) => (
                <Card key={c.group_id} className="p-6 space-y-4">
                  <div className="flex items-start justify-between">
                    <div>
                      <h2 className="font-display font-bold text-lg">{c.group_name}</h2>
                      <p className="text-xs text-slate-500">
                        {c.restaurant_name || "Flexible Restaurant"} · {c.total_items_count} items
                      </p>
                    </div>
                    <Badge variant={c.over_group_budget ? "danger" : "success"}>
                      {c.over_group_budget ? "Over Budget" : "Within Budget"}
                    </Badge>
                  </div>

                  <div className="rounded-xl bg-slate-50 dark:bg-slate-800/60 p-3.5 space-y-1 text-xs">
                    <div className="flex justify-between">
                      <span className="text-slate-500">Items Subtotal</span>
                      <span className="font-semibold">{formatINR(c.items_subtotal)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">Estimated Total</span>
                      <span className="font-bold text-[#FC8019]">{formatINR(c.estimated_total)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">Remaining Budget</span>
                      <span className="font-semibold text-emerald-600">{formatINR(c.remaining_budget)}</span>
                    </div>
                  </div>

                  <div className="flex gap-2">
                    <Link href={`/group/${c.group_id}`} className="flex-1">
                      <Button variant="outline" size="sm" className="w-full">
                        Edit in Group Room
                      </Button>
                    </Link>
                    <Link href={`/checkout?groupId=${c.group_id}`} className="flex-1">
                      <Button size="sm" className="w-full" disabled={c.total_items_count === 0}>
                        Checkout
                        <ArrowRight className="h-3.5 w-3.5" />
                      </Button>
                    </Link>
                  </div>
                </Card>
              ))}
            </div>
          )}
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
