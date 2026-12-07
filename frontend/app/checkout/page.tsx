"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { CheckCircle2, CreditCard, ShieldCheck, Wallet } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { Badge, Button, Card, EmptyState, Skeleton } from "@/components/ui";
import { useToast } from "@/hooks/useToast";
import { formatINR } from "@/lib/utils";
import { apiRequest } from "@/services/api";
import type { GroupSummary, Order } from "@/types";

interface BillPreview {
  split_method: string;
  items_subtotal: string | number;
  discount_amount: string | number;
  delivery_fee: string | number;
  tax_amount: string | number;
  total_amount: string | number;
  allocations: {
    user_id: string;
    user_name: string;
    item_subtotal: string | number;
    discount_share: string | number;
    delivery_share: string | number;
    tax_share: string | number;
    final_amount: string | number;
  }[];
}

function CheckoutContent() {
  const params = useSearchParams();
  const router = useRouter();
  const { toast } = useToast();

  const [groups, setGroups] = useState<GroupSummary[]>([]);
  const [selectedGroupId, setSelectedGroupId] = useState(params.get("groupId") || "");
  const [splitMethod, setSplitMethod] = useState<"proportional" | "equal">("proportional");
  const [paymentMethod, setPaymentMethod] = useState<"simulated_online" | "cod_demo" | "razorpay_test">(
    "simulated_online"
  );
  const [deliveryLocation, setDeliveryLocation] = useState("");
  const [bill, setBill] = useState<BillPreview | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    apiRequest<GroupSummary[]>("/api/groups")
      .then((list) => {
        const open = list.filter((g) => g.status === "open" || g.status === "locked");
        setGroups(open);
        const initial = params.get("groupId") || open[0]?.id || "";
        setSelectedGroupId(initial);
        const match = open.find((g) => g.id === initial);
        if (match) {
          setDeliveryLocation(match.delivery_location);
          setSplitMethod(match.split_method);
        }
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [params]);

  useEffect(() => {
    if (!selectedGroupId) {
      setBill(null);
      return;
    }
    const grp = groups.find((g) => g.id === selectedGroupId);
    if (grp && !deliveryLocation) setDeliveryLocation(grp.delivery_location);
    apiRequest<BillPreview>(
      `/api/groups/${selectedGroupId}/bill-preview?split_method=${splitMethod}`
    )
      .then(setBill)
      .catch(() => setBill(null));
  }, [selectedGroupId, splitMethod, groups, deliveryLocation]);

  const handlePlaceOrderAndPay = async () => {
    if (!selectedGroupId) return;
    setSubmitting(true);
    try {
      const order = await apiRequest<Order>(`/api/groups/${selectedGroupId}/checkout`, {
        method: "POST",
        body: JSON.stringify({
          delivery_location: deliveryLocation || undefined,
          split_method: splitMethod,
          payment_method: paymentMethod,
        }),
      });

      // Create & verify backend payment for current user's split (simulated sandbox / demo)
      const payment = await apiRequest<{
        id: string;
        provider_order_id: string;
      }>("/api/payments/create", {
        method: "POST",
        body: JSON.stringify({
          order_id: order.id,
          method: paymentMethod,
        }),
      });

      await apiRequest("/api/payments/verify", {
        method: "POST",
        body: JSON.stringify({
          payment_id: payment.id,
          provider_order_id: payment.provider_order_id,
          simulate_outcome: "paid",
        }),
      });

      toast({
        title: `Group Order ${order.order_number} Confirmed!`,
        description: "Your individual split payment was verified in sandbox mode.",
        type: "success",
      });
      router.push(`/orders?orderId=${order.id}`);
    } catch (err: unknown) {
      toast({
        title: "Checkout Failed",
        description: err instanceof Error ? err.message : "Could not complete checkout",
        type: "error",
      });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="font-display text-2xl sm:text-3xl font-bold">
              Bill Split &amp; Checkout
            </h1>
            <Badge variant="warning">Sandbox Demo</Badge>
          </div>
          <p className="text-sm text-slate-500 mt-1">
            Review individual splits, confirm drop point, and process backend-verified demo payments.
          </p>
        </div>

        {groups.length > 0 && (
          <select
            value={selectedGroupId}
            onChange={(e) => {
              setSelectedGroupId(e.target.value);
              const g = groups.find((x) => x.id === e.target.value);
              if (g) setDeliveryLocation(g.delivery_location);
            }}
            className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-3.5 py-2 text-sm font-semibold"
          >
            {groups.map((g) => (
              <option key={g.id} value={g.id}>
                {g.name} ({g.invitation_code})
              </option>
            ))}
          </select>
        )}
      </div>

      {loading ? (
        <Skeleton className="h-72" />
      ) : !selectedGroupId || !bill || bill.allocations.length === 0 ? (
        <EmptyState
          icon={<CreditCard className="h-6 w-6" />}
          title="Nothing ready for checkout"
          description="Add food items inside an open group room before checking out."
          action={
            <Button onClick={() => router.push("/groups")}>Go to Group Orders</Button>
          }
        />
      ) : (
        <div className="grid lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-5">
            {/* Split Method Selector */}
            <Card className="p-6 space-y-4">
              <h2 className="font-display font-bold text-lg">1. Shared Charges Allocation Method</h2>
              <div className="grid sm:grid-cols-2 gap-3">
                <button
                  onClick={() => setSplitMethod("proportional")}
                  className={`p-4 rounded-2xl border text-left transition-all ${
                    splitMethod === "proportional"
                      ? "border-[#FC8019] bg-orange-50/70 dark:bg-orange-950/30"
                      : "border-slate-200 dark:border-slate-700"
                  }`}
                >
                  <p className="font-bold text-sm">Proportional to Food Subtotal</p>
                  <p className="text-xs text-slate-500 mt-1">
                    Discounts, delivery &amp; GST scale fairly with what each member ordered.
                  </p>
                </button>
                <button
                  onClick={() => setSplitMethod("equal")}
                  className={`p-4 rounded-2xl border text-left transition-all ${
                    splitMethod === "equal"
                      ? "border-[#FC8019] bg-orange-50/70 dark:bg-orange-950/30"
                      : "border-slate-200 dark:border-slate-700"
                  }`}
                >
                  <p className="font-bold text-sm">Equal Shared Charges</p>
                  <p className="text-xs text-slate-500 mt-1">
                    Delivery, tax &amp; discount split equally across all participating members.
                  </p>
                </button>
              </div>
            </Card>

            {/* Individual Bills Table */}
            <Card className="p-6 space-y-4">
              <h2 className="font-display font-bold text-lg">2. Individual Bill Breakdown</h2>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-xs text-slate-400 border-b border-slate-100 dark:border-slate-800">
                      <th className="pb-2">Member</th>
                      <th className="pb-2 text-right">Items</th>
                      <th className="pb-2 text-right">Discount</th>
                      <th className="pb-2 text-right">Delivery + Tax</th>
                      <th className="pb-2 text-right">Payable</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {bill.allocations.map((a) => (
                      <tr key={a.user_id}>
                        <td className="py-3 font-semibold">{a.user_name}</td>
                        <td className="py-3 text-right">{formatINR(a.item_subtotal)}</td>
                        <td className="py-3 text-right text-emerald-600">
                          -{formatINR(a.discount_share)}
                        </td>
                        <td className="py-3 text-right text-slate-500">
                          {formatINR(Number(a.delivery_share) + Number(a.tax_share))}
                        </td>
                        <td className="py-3 text-right font-bold text-[#FC8019]">
                          {formatINR(a.final_amount)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>

            {/* Delivery & Payment Method */}
            <Card className="p-6 space-y-4">
              <h2 className="font-display font-bold text-lg">3. Delivery &amp; Payment Sandbox</h2>
              <div>
                <label className="block text-xs font-semibold mb-1">Delivery Drop Location</label>
                <input
                  value={deliveryLocation}
                  onChange={(e) => setDeliveryLocation(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3.5 py-2.5 text-sm"
                />
              </div>

              <div className="grid sm:grid-cols-3 gap-3">
                {[
                  ["simulated_online", "Simulated Online UPI/Card"],
                  ["cod_demo", "Cash on Delivery (Demo)"],
                  ["razorpay_test", "Razorpay Sandbox Mode"],
                ].map(([key, label]) => (
                  <button
                    key={key}
                    type="button"
                    onClick={() =>
                      setPaymentMethod(key as "simulated_online" | "cod_demo" | "razorpay_test")
                    }
                    className={`p-3 rounded-xl border text-xs font-semibold text-left ${
                      paymentMethod === key
                        ? "border-[#FC8019] bg-orange-50/70 dark:bg-orange-950/30 text-[#FC8019]"
                        : "border-slate-200 dark:border-slate-700"
                    }`}
                  >
                    <Wallet className="h-4 w-4 mb-1.5" />
                    {label}
                  </button>
                ))}
              </div>
            </Card>
          </div>

          {/* Order Summary Sidebar */}
          <div>
            <Card className="p-6 sticky top-24 space-y-4">
              <h3 className="font-display font-bold text-lg">Final Group Summary</h3>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between text-slate-500">
                  <span>Items Subtotal</span>
                  <span>{formatINR(bill.items_subtotal)}</span>
                </div>
                <div className="flex justify-between text-emerald-600">
                  <span>Discount</span>
                  <span>-{formatINR(bill.discount_amount)}</span>
                </div>
                <div className="flex justify-between text-slate-500">
                  <span>Delivery Fee</span>
                  <span>{formatINR(bill.delivery_fee)}</span>
                </div>
                <div className="flex justify-between text-slate-500">
                  <span>GST / Taxes</span>
                  <span>{formatINR(bill.tax_amount)}</span>
                </div>
                <div className="flex justify-between font-bold text-lg pt-3 border-t border-slate-100 dark:border-slate-800">
                  <span>Group Total</span>
                  <span className="text-[#FC8019]">{formatINR(bill.total_amount)}</span>
                </div>
              </div>

              <div className="rounded-xl bg-slate-50 dark:bg-slate-800/60 p-3 text-xs text-slate-500 flex items-start gap-2">
                <ShieldCheck className="h-4 w-4 text-emerald-500 shrink-0 mt-0.5" />
                <span>
                  Simulated transaction verified on backend. No real card data is collected or stored.
                </span>
              </div>

              <Button
                className="w-full"
                size="lg"
                disabled={submitting}
                onClick={handlePlaceOrderAndPay}
              >
                <CheckCircle2 className="h-5 w-5" />
                {submitting ? "Confirming Order..." : "Confirm Group Order & Pay My Share"}
              </Button>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}

export default function CheckoutPage() {
  return (
    <ProtectedRoute>
      <AppShell>
        <Suspense fallback={<Skeleton className="h-96" />}>
          <CheckoutContent />
        </Suspense>
      </AppShell>
    </ProtectedRoute>
  );
}
