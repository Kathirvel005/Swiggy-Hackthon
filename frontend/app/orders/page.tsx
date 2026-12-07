"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { CheckCircle2, Clock, CreditCard, Package, Truck } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { Badge, Button, Card, EmptyState, Skeleton, VegMark } from "@/components/ui";
import { useAuth } from "@/hooks/useAuth";
import { useToast } from "@/hooks/useToast";
import { formatDateTime, formatINR } from "@/lib/utils";
import { apiRequest } from "@/services/api";
import type { Order } from "@/types";

const STEPS = [
  { key: "confirmed", label: "Group Order Confirmed" },
  { key: "preparing", label: "Restaurant Preparing" },
  { key: "ready", label: "Food Ready" },
  { key: "out_for_delivery", label: "Out for Delivery" },
  { key: "delivered", label: "Delivered" },
];

function OrdersContent() {
  const params = useSearchParams();
  const { user } = useAuth();
  const { toast } = useToast();

  const [orders, setOrders] = useState<Order[]>([]);
  const [selectedId, setSelectedId] = useState<string>(params.get("orderId") || "");
  const [loading, setLoading] = useState(true);
  const [updating, setUpdating] = useState(false);

  const loadOrders = async () => {
    try {
      const list = await apiRequest<Order[]>("/api/orders");
      setOrders(list);
      if (!selectedId && list.length > 0) {
        setSelectedId(params.get("orderId") || list[0].id);
      }
    } catch (err: unknown) {
      toast({
        title: "Failed to load orders",
        description: err instanceof Error ? err.message : "Error",
        type: "error",
      });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadOrders();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const selected = orders.find((o) => o.id === selectedId) || orders[0] || null;

  const advanceStatus = async (orderId: string) => {
    setUpdating(true);
    try {
      const updated = await apiRequest<Order>(`/api/orders/${orderId}/advance-status`, {
        method: "POST",
      });
      setOrders((prev) => prev.map((o) => (o.id === orderId ? updated : o)));
      toast({
        title: "Simulated Status Updated",
        description: `Order ${updated.order_number} is now ${updated.status.replace("_", " ")}`,
        type: "success",
      });
    } catch (err: unknown) {
      toast({
        title: "Could not advance status",
        description: err instanceof Error ? err.message : "Error",
        type: "error",
      });
    } finally {
      setUpdating(false);
    }
  };

  const payMySplit = async (order: Order, allocationId: string) => {
    try {
      const payment = await apiRequest<{ id: string; provider_order_id: string }>(
        "/api/payments/create",
        {
          method: "POST",
          body: JSON.stringify({
            order_id: order.id,
            allocation_id: allocationId,
            method: "simulated_online",
          }),
        }
      );
      await apiRequest("/api/payments/verify", {
        method: "POST",
        body: JSON.stringify({
          payment_id: payment.id,
          provider_order_id: payment.provider_order_id,
          simulate_outcome: "paid",
        }),
      });
      toast({ title: "Your split payment is marked Paid (Demo)!", type: "success" });
      loadOrders();
    } catch (err: unknown) {
      toast({
        title: "Payment failed",
        description: err instanceof Error ? err.message : "Error",
        type: "error",
      });
    }
  };

  const currentStepIdx = selected ? STEPS.findIndex((s) => s.key === selected.status) : 0;

  return (
    <div className="space-y-6">
      <div>
        <div className="flex items-center gap-2">
          <h1 className="font-display text-2xl sm:text-3xl font-bold">Order Tracking &amp; Bills</h1>
          <Badge variant="warning">Simulated Tracking</Badge>
        </div>
        <p className="text-sm text-slate-500 mt-1">
          Monitor group order milestones, itemized receipts, and individual payment settlement.
        </p>
      </div>

      {loading ? (
        <Skeleton className="h-72" />
      ) : orders.length === 0 ? (
        <EmptyState
          icon={<Package className="h-6 w-6" />}
          title="No orders placed yet"
          description="Checkout a group cart to see live order progress and split bills here."
        />
      ) : (
        <div className="grid lg:grid-cols-3 gap-6">
          {/* Orders List */}
          <div className="space-y-3">
            {orders.map((o) => (
              <button
                key={o.id}
                onClick={() => setSelectedId(o.id)}
                className={`w-full text-left rounded-2xl p-4 border transition-all ${
                  selected?.id === o.id
                    ? "bg-white dark:bg-slate-900 border-[#FC8019] shadow-soft"
                    : "bg-white/70 dark:bg-slate-900/60 border-slate-200 dark:border-slate-800"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono font-bold text-sm">{o.order_number}</span>
                  <Badge variant={o.status === "delivered" ? "success" : "orange"}>
                    {o.status.replace("_", " ")}
                  </Badge>
                </div>
                <p className="text-xs text-slate-500 mt-1">
                  {o.group_name || "Group Order"} · {o.restaurant_name || "Sample Kitchen"}
                </p>
                <div className="flex items-center justify-between mt-2 text-xs">
                  <span className="text-slate-400">{formatDateTime(o.created_at)}</span>
                  <span className="font-bold">{formatINR(o.total_amount)}</span>
                </div>
              </button>
            ))}
          </div>

          {/* Active Order Details */}
          {selected && (
            <div className="lg:col-span-2 space-y-5">
              <Card className="p-6 space-y-5">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div>
                    <h2 className="font-display text-xl font-bold">
                      Order {selected.order_number}
                    </h2>
                    <p className="text-xs text-slate-500 mt-0.5">
                      {selected.restaurant_name} · Drop at {selected.delivery_location} · ETA ~
                      {selected.estimated_delivery_mins} mins
                    </p>
                  </div>
                  {selected.status !== "delivered" && (
                    <Button
                      size="sm"
                      variant="secondary"
                      disabled={updating}
                      onClick={() => advanceStatus(selected.id)}
                    >
                      <Truck className="h-4 w-4" />
                      {updating ? "Updating..." : "Simulate Next Status"}
                    </Button>
                  )}
                </div>

                {/* Progress Stepper */}
                <div className="grid grid-cols-5 gap-2">
                  {STEPS.map((st, idx) => {
                    const done = idx <= currentStepIdx;
                    return (
                      <div key={st.key} className="text-center">
                        <div
                          className={`h-2 rounded-full mb-2 ${
                            done ? "bg-[#FC8019]" : "bg-slate-200 dark:bg-slate-800"
                          }`}
                        />
                        <p
                          className={`text-[11px] font-semibold ${
                            done ? "text-[#14213D] dark:text-white" : "text-slate-400"
                          }`}
                        >
                          {st.label}
                        </p>
                      </div>
                    );
                  })}
                </div>

                {/* Timeline Events */}
                <div className="space-y-2.5 pt-2 border-t border-slate-100 dark:border-slate-800">
                  {selected.events.map((ev) => (
                    <div key={ev.id} className="flex items-start gap-2.5 text-xs">
                      <CheckCircle2 className="h-4 w-4 text-emerald-500 shrink-0 mt-0.5" />
                      <div className="flex-1">
                        <span className="font-semibold">{ev.title}</span> —{" "}
                        <span className="text-slate-500">{ev.description}</span>
                      </div>
                      <span className="text-slate-400 shrink-0 flex items-center gap-1">
                        <Clock className="h-3 w-3" />
                        {formatDateTime(ev.created_at)}
                      </span>
                    </div>
                  ))}
                </div>
              </Card>

              {/* Individual Payment Settlement */}
              <Card className="p-6 space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="font-display font-bold text-lg">Member Payment Status</h3>
                  <span className="text-xs text-slate-500 capitalize">
                    Split: {selected.split_method}
                  </span>
                </div>
                <div className="space-y-2.5">
                  {selected.allocations.map((al) => (
                    <div
                      key={al.id}
                      className="rounded-xl border border-slate-100 dark:border-slate-800 p-3.5 flex flex-wrap items-center justify-between gap-3"
                    >
                      <div>
                        <p className="font-semibold text-sm">{al.user_name}</p>
                        <p className="text-xs text-slate-500">
                          Food {formatINR(al.item_subtotal)} · Disc -{formatINR(al.discount_share)} ·
                          Shared {formatINR(Number(al.delivery_share) + Number(al.tax_share))}
                        </p>
                      </div>
                      <div className="flex items-center gap-3">
                        <span className="font-bold text-sm">{formatINR(al.final_amount)}</span>
                        <Badge
                          variant={
                            al.status === "paid"
                              ? "success"
                              : al.status === "failed"
                              ? "danger"
                              : "warning"
                          }
                        >
                          {al.status}
                        </Badge>
                        {al.status !== "paid" && (al.user_id === user?.id || user?.role === "platform_admin") && (
                          <Button size="sm" onClick={() => payMySplit(selected, al.id)}>
                            <CreditCard className="h-3.5 w-3.5" />
                            Pay Demo
                          </Button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </Card>

              {/* Ordered Items */}
              <Card className="p-6 space-y-3">
                <h3 className="font-display font-bold text-lg">Ordered Items</h3>
                <div className="divide-y divide-slate-100 dark:divide-slate-800">
                  {selected.items.map((it) => (
                    <div key={it.id} className="py-2.5 flex items-center justify-between text-sm">
                      <div className="flex items-center gap-2">
                        <VegMark isVeg={it.is_veg} />
                        <div>
                          <span className="font-semibold">{it.item_name}</span> × {it.quantity}
                          <p className="text-xs text-slate-400">Ordered by {it.user_name}</p>
                        </div>
                      </div>
                      <span className="font-semibold">{formatINR(it.total_price)}</span>
                    </div>
                  ))}
                </div>
              </Card>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default function OrdersPage() {
  return (
    <ProtectedRoute>
      <AppShell>
        <Suspense fallback={<Skeleton className="h-96" />}>
          <OrdersContent />
        </Suspense>
      </AppShell>
    </ProtectedRoute>
  );
}
