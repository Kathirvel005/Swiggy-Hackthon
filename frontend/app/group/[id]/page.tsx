"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  Bot,
  Check,
  Copy,
  CreditCard,
  Lock,
  Minus,
  Plus,
  QrCode,
  Radio,
  Sparkles,
  Trash2,
  Unlock,
  UserMinus,
  Users,
  X,
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { Badge, Button, Card, Skeleton, VegMark } from "@/components/ui";
import { useAuth } from "@/hooks/useAuth";
import { GroupWsEvent, useGroupWebSocket } from "@/hooks/useGroupWebSocket";
import { useToast } from "@/hooks/useToast";
import { formatINR } from "@/lib/utils";
import { apiRequest } from "@/services/api";
import type {
  GroupCart,
  GroupDetail,
  MenuItem,
  OptimizationPlan,
  Restaurant,
  RestaurantDetail,
} from "@/types";

export default function GroupRoomPage() {
  const params = useParams<{ id: string }>();
  const groupId = params.id;
  const router = useRouter();
  const { user } = useAuth();
  const { toast } = useToast();

  const [group, setGroup] = useState<GroupDetail | null>(null);
  const [cart, setCart] = useState<GroupCart | null>(null);
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [selectedRestId, setSelectedRestId] = useState<string>("");
  const [menuItems, setMenuItems] = useState<MenuItem[]>([]);
  const [loading, setLoading] = useState(true);

  const [showQrModal, setShowQrModal] = useState(false);
  const [showCancelConfirm, setShowCancelConfirm] = useState(false);
  const [copied, setCopied] = useState(false);
  const [noteByItem, setNoteByItem] = useState<Record<string, string>>({});

  // AI Optimizer State
  const [optimizing, setOptimizing] = useState(false);
  const [optPlans, setOptPlans] = useState<Record<string, OptimizationPlan> | null>(null);
  const [activeOptMode, setActiveOptMode] = useState<"cheapest" | "best_match" | "balanced">("balanced");

  const loadGroupAndCart = useCallback(async () => {
    try {
      const [gData, cData, rList] = await Promise.all([
        apiRequest<GroupDetail>(`/api/groups/${groupId}`),
        apiRequest<GroupCart>(`/api/groups/${groupId}/cart`),
        apiRequest<Restaurant[]>("/api/restaurants"),
      ]);
      setGroup(gData);
      setCart(cData);
      setRestaurants(rList);
      const restId = gData.restaurant_id || cData.restaurant_id || (rList[0]?.id ?? "");
      setSelectedRestId((prev) => prev || restId);
    } catch (err: unknown) {
      toast({
        title: "Unable to load group room",
        description: err instanceof Error ? err.message : "Access denied or group missing",
        type: "error",
      });
    } finally {
      setLoading(false);
    }
  }, [groupId, toast]);

  useEffect(() => {
    loadGroupAndCart();
  }, [loadGroupAndCart]);

  useEffect(() => {
    if (!selectedRestId) return;
    apiRequest<RestaurantDetail>(`/api/restaurants/${selectedRestId}`)
      .then((detail) => setMenuItems(detail.menu_items))
      .catch(() => {});
  }, [selectedRestId]);

  const handleWsEvent = useCallback(
    (ev: GroupWsEvent) => {
      if (ev.cart) {
        setCart(ev.cart);
      }
      if (ev.event === "cart_updated" && ev.actor_name && ev.actor_name !== user?.full_name) {
        toast({
          title: "Shared Cart Updated",
          description: `${ev.actor_name} updated ${ev.item_name || "the cart"}`,
          type: "info",
        });
      }
      if (ev.event === "member_joined" || ev.event === "member_left" || ev.event === "member_removed" || ev.event === "group_updated") {
        loadGroupAndCart();
      }
      if (ev.event === "order_created" && ev.order_id) {
        toast({
          title: `Order ${ev.order_number} Confirmed!`,
          description: "Redirecting to order tracking...",
          type: "success",
        });
        router.push(`/orders?orderId=${ev.order_id}`);
      }
    },
    [user?.full_name, toast, loadGroupAndCart, router]
  );

  const { connected } = useGroupWebSocket(groupId, handleWsEvent);

  const isAdmin = Boolean(
    user &&
      group &&
      (user.role === "platform_admin" ||
        group.creator_id === user.id ||
        group.members.some((m) => m.user_id === user.id && m.role === "admin"))
  );

  const addMenuItem = async (item: MenuItem) => {
    try {
      const updated = await apiRequest<GroupCart>(`/api/groups/${groupId}/cart/items`, {
        method: "POST",
        body: JSON.stringify({
          menu_item_id: item.id,
          quantity: 1,
          special_instructions: noteByItem[item.id] || undefined,
        }),
      });
      setCart(updated);
      toast({ title: `Added ${item.name}`, type: "success" });
    } catch (err: unknown) {
      toast({
        title: "Cannot add item",
        description: err instanceof Error ? err.message : "Error",
        type: "error",
      });
    }
  };

  const updateCartQty = async (cartItemId: string, nextQty: number) => {
    try {
      const updated =
        nextQty <= 0
          ? await apiRequest<GroupCart>(`/api/cart/items/${cartItemId}`, { method: "DELETE" })
          : await apiRequest<GroupCart>(`/api/cart/items/${cartItemId}`, {
              method: "PUT",
              body: JSON.stringify({ quantity: nextQty }),
            });
      setCart(updated);
    } catch (err: unknown) {
      toast({
        title: "Update failed",
        description: err instanceof Error ? err.message : "Error",
        type: "error",
      });
    }
  };

  const toggleLock = async () => {
    if (!group) return;
    try {
      const updated = await apiRequest<GroupDetail>(`/api/groups/${group.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_locked: !group.is_locked }),
      });
      setGroup(updated);
      toast({
        title: updated.is_locked ? "Group Locked" : "Group Unlocked",
        type: "info",
      });
    } catch (err: unknown) {
      toast({
        title: "Failed to update lock",
        description: err instanceof Error ? err.message : "Error",
        type: "error",
      });
    }
  };

  const removeMember = async (memberUserId: string) => {
    if (!group) return;
    try {
      await apiRequest(`/api/groups/${group.id}/members/${memberUserId}`, {
        method: "DELETE",
      });
      toast({ title: "Member removed", type: "info" });
      loadGroupAndCart();
    } catch (err: unknown) {
      toast({
        title: "Failed to remove member",
        description: err instanceof Error ? err.message : "Error",
        type: "error",
      });
    }
  };

  const cancelGroup = async () => {
    if (!group) return;
    try {
      await apiRequest(`/api/groups/${group.id}/cancel`, { method: "POST" });
      toast({ title: "Group order cancelled", type: "info" });
      setShowCancelConfirm(false);
      loadGroupAndCart();
    } catch (err: unknown) {
      toast({
        title: "Cancel failed",
        description: err instanceof Error ? err.message : "Error",
        type: "error",
      });
    }
  };

  const runOptimizer = async () => {
    if (!group) return;
    setOptimizing(true);
    try {
      const res = await apiRequest<{
        selected_mode: string;
        plans: Record<string, OptimizationPlan>;
      }>("/api/ai/optimize-budget", {
        method: "POST",
        body: JSON.stringify({
          group_id: group.id,
          restaurant_id: group.restaurant_id || undefined,
          mode: activeOptMode,
        }),
      });
      setOptPlans(res.plans);
      toast({ title: "AI Budget Optimization Ready!", type: "success" });
    } catch (err: unknown) {
      toast({
        title: "Optimization Failed",
        description: err instanceof Error ? err.message : "Error",
        type: "error",
      });
    } finally {
      setOptimizing(false);
    }
  };

  const applyRecommendation = async (recId: string) => {
    try {
      const res = await apiRequest<{ cart: GroupCart }>(
        `/api/ai/recommendations/${recId}/action`,
        {
          method: "POST",
          body: JSON.stringify({ status: "accepted" }),
        }
      );
      setCart(res.cart);
      toast({
        title: "AI Plan Applied to Shared Cart!",
        description: "All group members see the updated cart live.",
        type: "success",
      });
      loadGroupAndCart();
    } catch (err: unknown) {
      toast({
        title: "Could not apply plan",
        description: err instanceof Error ? err.message : "Error",
        type: "error",
      });
    }
  };

  const copyCode = () => {
    if (!group) return;
    navigator.clipboard?.writeText(group.invitation_code);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const activePlan = optPlans ? optPlans[activeOptMode] : null;

  return (
    <ProtectedRoute>
      <AppShell>
        {loading || !group || !cart ? (
          <div className="space-y-4">
            <Skeleton className="h-32" />
            <div className="grid lg:grid-cols-3 gap-6">
              <Skeleton className="h-96 lg:col-span-2" />
              <Skeleton className="h-96" />
            </div>
          </div>
        ) : (
          <div className="space-y-6">
            {/* Group Header */}
            <Card className="p-6">
              <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h1 className="font-display text-2xl font-bold">{group.name}</h1>
                    <Badge variant={group.status === "open" ? "success" : "warning"}>
                      {group.status.toUpperCase()}
                    </Badge>
                    <Badge variant={connected ? "veg" : "default"}>
                      <Radio className="h-3 w-3" />
                      {connected ? "Live WebSocket Sync" : "Reconnecting..."}
                    </Badge>
                  </div>
                  <p className="text-sm text-slate-500 mt-1">
                    {group.restaurant_name || "Flexible Restaurant Mode"} · Drop at{" "}
                    <strong>{group.delivery_location}</strong> · Split:{" "}
                    <span className="capitalize font-semibold">{group.split_method}</span>
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    onClick={copyCode}
                    className="inline-flex items-center gap-2 rounded-xl border border-orange-200 bg-orange-50 px-3.5 py-2 text-xs font-mono font-bold text-[#FC8019]"
                  >
                    Code: {group.invitation_code}
                    {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
                  </button>
                  <Button variant="outline" size="sm" onClick={() => setShowQrModal(true)}>
                    <QrCode className="h-4 w-4" />
                    QR Invite
                  </Button>
                  {isAdmin && group.status !== "ordered" && group.status !== "cancelled" && (
                    <>
                      <Button variant="outline" size="sm" onClick={toggleLock}>
                        {group.is_locked ? <Unlock className="h-4 w-4" /> : <Lock className="h-4 w-4" />}
                        {group.is_locked ? "Unlock" : "Lock"}
                      </Button>
                      <Button variant="danger" size="sm" onClick={() => setShowCancelConfirm(true)}>
                        Cancel
                      </Button>
                    </>
                  )}
                </div>
              </div>

              {/* Budget Bar */}
              <div className="mt-5 grid grid-cols-2 sm:grid-cols-4 gap-3 pt-4 border-t border-slate-100 dark:border-slate-800">
                <div>
                  <p className="text-xs text-slate-400">Group Budget</p>
                  <p className="font-bold text-base">{formatINR(cart.total_budget)}</p>
                </div>
                <div>
                  <p className="text-xs text-slate-400">Estimated Total</p>
                  <p className={`font-bold text-base ${cart.over_group_budget ? "text-red-600" : "text-[#14213D] dark:text-white"}`}>
                    {formatINR(cart.estimated_total)}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-slate-400">Remaining Budget</p>
                  <p className={`font-bold text-base ${Number(cart.remaining_budget) < 0 ? "text-red-600" : "text-emerald-600"}`}>
                    {formatINR(cart.remaining_budget)}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-slate-400">Members</p>
                  <p className="font-bold text-base">
                    {group.member_count} / {group.max_members}
                  </p>
                </div>
              </div>
            </Card>

            {/* Main Grid: Menu + AI Optimizer on Left, Live Shared Cart on Right */}
            <div className="grid lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2 space-y-6">
                {/* AI Budget Optimizer Panel */}
                <Card className="p-6 border-orange-100 dark:border-slate-800">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <div className="flex items-center gap-2.5">
                      <div className="h-10 w-10 rounded-xl bg-orange-50 text-[#FC8019] flex items-center justify-center">
                        <Bot className="h-5 w-5" />
                      </div>
                      <div>
                        <h2 className="font-display font-bold text-lg">AI Budget Optimizer</h2>
                        <p className="text-xs text-slate-500">
                          Python constrained solver respecting member dietary &amp; allergy tags
                        </p>
                      </div>
                    </div>
                    <Button size="sm" onClick={runOptimizer} disabled={optimizing}>
                      <Sparkles className="h-4 w-4" />
                      {optimizing ? "Optimizing..." : "Optimize Group Order"}
                    </Button>
                  </div>

                  {optPlans && (
                    <div className="mt-5 space-y-4">
                      <div className="flex flex-wrap gap-2">
                        {(
                          [
                            ["cheapest", "Cheapest Combination"],
                            ["best_match", "Best Preference Match"],
                            ["balanced", "Balanced Budget Option"],
                          ] as const
                        ).map(([modeKey, label]) => (
                          <button
                            key={modeKey}
                            onClick={() => setActiveOptMode(modeKey)}
                            className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition-colors ${
                              activeOptMode === modeKey
                                ? "bg-[#14213D] text-white"
                                : "bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300"
                            }`}
                          >
                            {label}
                          </button>
                        ))}
                      </div>

                      {activePlan && (
                        <div className="rounded-2xl bg-slate-50 dark:bg-slate-800/60 p-4 space-y-3">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="font-bold text-sm">
                              {activePlan.feasible
                                ? `${activePlan.restaurant_name} · Total ${formatINR(activePlan.total_cost)}`
                                : "Budget Constraint Alert"}
                            </span>
                            {activePlan.feasible && (
                              <Badge variant="success">
                                Saves {formatINR(activePlan.estimated_savings)}
                              </Badge>
                            )}
                          </div>
                          <p className="text-xs text-slate-600 dark:text-slate-300">
                            {activePlan.reason}
                          </p>

                          {activePlan.feasible ? (
                            <>
                              <div className="space-y-2">
                                {activePlan.allocations.map((a) => (
                                  <div
                                    key={a.member_id}
                                    className="flex items-center justify-between text-xs bg-white dark:bg-slate-900 rounded-xl p-2.5 border border-slate-100 dark:border-slate-700"
                                  >
                                    <div className="flex items-center gap-2">
                                      <VegMark isVeg={a.is_veg} />
                                      <div>
                                        <span className="font-semibold">{a.member_name}:</span>{" "}
                                        <span>{a.item_name}</span>
                                        <p className="text-[11px] text-slate-400">{a.match_reason}</p>
                                      </div>
                                    </div>
                                    <span className="font-bold text-[#FC8019]">
                                      {formatINR(a.total_member_payable)}
                                    </span>
                                  </div>
                                ))}
                              </div>
                              {activePlan.recommendation_id && !group.is_locked && (
                                <Button
                                  size="sm"
                                  onClick={() => applyRecommendation(activePlan.recommendation_id!)}
                                >
                                  Accept &amp; Apply to Shared Cart
                                </Button>
                              )}
                            </>
                          ) : (
                            <ul className="list-disc pl-5 text-xs text-amber-700 dark:text-amber-300 space-y-1">
                              {activePlan.alternatives.map((alt, i) => (
                                <li key={i}>{alt}</li>
                              ))}
                            </ul>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </Card>

                {/* Add Food Menu */}
                <Card className="p-6 space-y-4">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <div>
                      <h2 className="font-display font-bold text-lg">Add Food to Your Personal Cart</h2>
                      <p className="text-xs text-slate-500">
                        Sample menu items · Changes broadcast instantly to all group members
                      </p>
                    </div>
                    {!group.restaurant_id && (
                      <select
                        value={selectedRestId}
                        onChange={(e) => setSelectedRestId(e.target.value)}
                        className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs font-semibold"
                      >
                        {restaurants.map((r) => (
                          <option key={r.id} value={r.id}>
                            {r.name}
                          </option>
                        ))}
                      </select>
                    )}
                  </div>

                  <div className="grid sm:grid-cols-2 gap-3">
                    {menuItems.map((item) => (
                      <div
                        key={item.id}
                        className="rounded-xl border border-slate-100 dark:border-slate-800 p-3.5 flex flex-col justify-between gap-3"
                      >
                        <div>
                          <div className="flex items-center justify-between gap-2">
                            <div className="flex items-center gap-2 min-w-0">
                              <VegMark isVeg={item.is_veg} />
                              <span className="font-semibold text-sm truncate">{item.name}</span>
                            </div>
                            <span className="font-bold text-sm shrink-0">
                              {formatINR(item.price)}
                            </span>
                          </div>
                          <p className="text-xs text-slate-500 line-clamp-2 mt-1">
                            {item.description}
                          </p>
                        </div>

                        <div className="flex items-center gap-2">
                          <input
                            type="text"
                            placeholder="Note (e.g. less spicy)"
                            value={noteByItem[item.id] || ""}
                            onChange={(e) =>
                              setNoteByItem((prev) => ({ ...prev, [item.id]: e.target.value }))
                            }
                            className="flex-1 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-2.5 py-1.5 text-xs"
                          />
                          <Button
                            size="sm"
                            disabled={group.is_locked || group.status !== "open"}
                            onClick={() => addMenuItem(item)}
                          >
                            <Plus className="h-3.5 w-3.5" />
                            Add
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                </Card>

                {/* Group Members List */}
                <Card className="p-6 space-y-3">
                  <div className="flex items-center gap-2">
                    <Users className="h-5 w-5 text-[#FC8019]" />
                    <h2 className="font-display font-bold text-lg">Group Members ({group.members.length})</h2>
                  </div>
                  <div className="divide-y divide-slate-100 dark:divide-slate-800">
                    {group.members.map((m) => (
                      <div key={m.id} className="py-3 flex items-center justify-between gap-3">
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="font-semibold text-sm">{m.full_name}</span>
                            <Badge variant={m.role === "admin" ? "orange" : "default"}>
                              {m.role}
                            </Badge>
                            <Badge variant={m.dietary_type === "veg" || m.dietary_type === "vegan" ? "veg" : "nonveg"}>
                              {m.dietary_type}
                            </Badge>
                          </div>
                          <p className="text-xs text-slate-500 mt-0.5">
                            {m.dietary_note || "No dietary note"}
                            {m.allergies.length > 0 ? ` · Allergies: ${m.allergies.join(", ")}` : ""}
                          </p>
                        </div>
                        <div className="flex items-center gap-3">
                          <span className="text-sm font-bold">{formatINR(m.member_subtotal)}</span>
                          {isAdmin && m.user_id !== group.creator_id && (
                            <button
                              onClick={() => removeMember(m.user_id)}
                              title="Remove member"
                              className="p-1.5 rounded-lg text-red-500 hover:bg-red-50"
                            >
                              <UserMinus className="h-4 w-4" />
                            </button>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </Card>
              </div>

              {/* Right Column: Live Shared Cart */}
              <div className="space-y-4">
                <Card className="p-5 sticky top-24 space-y-4">
                  <div className="flex items-center justify-between">
                    <h2 className="font-display font-bold text-lg">Shared Group Cart</h2>
                    <Badge variant="orange">{cart.total_items_count} items</Badge>
                  </div>

                  {cart.items.length === 0 ? (
                    <p className="text-sm text-slate-500 py-8 text-center">
                      Cart is empty. Add items from the menu or run AI Budget Optimizer!
                    </p>
                  ) : (
                    <div className="space-y-4 max-h-[360px] overflow-y-auto pr-1">
                      {cart.member_carts
                        .filter((mc) => mc.items.length > 0)
                        .map((mc) => (
                          <div key={mc.user_id} className="space-y-2">
                            <div className="flex items-center justify-between text-xs font-bold text-slate-500 uppercase">
                              <span>{mc.user_name}</span>
                              <span className={mc.over_individual_budget ? "text-red-500" : ""}>
                                {formatINR(mc.subtotal)}
                              </span>
                            </div>
                            {mc.items.map((ci) => {
                              const canEdit = ci.user_id === user?.id || isAdmin;
                              return (
                                <div
                                  key={ci.id}
                                  className="rounded-xl bg-slate-50 dark:bg-slate-800/70 p-2.5 flex items-center justify-between gap-2"
                                >
                                  <div className="min-w-0">
                                    <div className="flex items-center gap-1.5">
                                      <VegMark isVeg={ci.is_veg} />
                                      <p className="text-xs font-semibold truncate">{ci.item_name}</p>
                                    </div>
                                    <p className="text-[11px] text-slate-500">
                                      {formatINR(ci.unit_price)} × {ci.quantity} ={" "}
                                      <strong>{formatINR(ci.line_total)}</strong>
                                    </p>
                                    {ci.special_instructions && (
                                      <p className="text-[10px] text-orange-600 italic">
                                        &ldquo;{ci.special_instructions}&rdquo;
                                      </p>
                                    )}
                                  </div>

                                  {canEdit && !group.is_locked && group.status === "open" && (
                                    <div className="flex items-center gap-1 shrink-0">
                                      <button
                                        onClick={() => updateCartQty(ci.id, ci.quantity - 1)}
                                        className="h-6 w-6 rounded-md bg-white dark:bg-slate-700 border border-slate-200 dark:border-slate-600 flex items-center justify-center"
                                        aria-label="Decrease quantity"
                                      >
                                        <Minus className="h-3 w-3" />
                                      </button>
                                      <span className="text-xs font-bold w-5 text-center">
                                        {ci.quantity}
                                      </span>
                                      <button
                                        onClick={() => updateCartQty(ci.id, ci.quantity + 1)}
                                        className="h-6 w-6 rounded-md bg-white dark:bg-slate-700 border border-slate-200 dark:border-slate-600 flex items-center justify-center"
                                        aria-label="Increase quantity"
                                      >
                                        <Plus className="h-3 w-3" />
                                      </button>
                                      <button
                                        onClick={() => updateCartQty(ci.id, 0)}
                                        className="h-6 w-6 rounded-md text-red-500 hover:bg-red-50 flex items-center justify-center"
                                        aria-label="Remove item"
                                      >
                                        <Trash2 className="h-3 w-3" />
                                      </button>
                                    </div>
                                  )}
                                </div>
                              );
                            })}
                          </div>
                        ))}
                    </div>
                  )}

                  {/* Totals Breakdown */}
                  <div className="pt-3 border-t border-slate-100 dark:border-slate-800 space-y-1.5 text-xs">
                    <div className="flex justify-between text-slate-500">
                      <span>Items Subtotal</span>
                      <span>{formatINR(cart.items_subtotal)}</span>
                    </div>
                    <div className="flex justify-between text-emerald-600">
                      <span>Restaurant Discount</span>
                      <span>-{formatINR(cart.estimated_discount)}</span>
                    </div>
                    <div className="flex justify-between text-slate-500">
                      <span>Delivery Fee</span>
                      <span>{formatINR(cart.estimated_delivery_fee)}</span>
                    </div>
                    <div className="flex justify-between text-slate-500">
                      <span>Estimated Tax (GST)</span>
                      <span>{formatINR(cart.estimated_tax)}</span>
                    </div>
                    <div className="flex justify-between font-bold text-base pt-2 border-t border-slate-100 dark:border-slate-800">
                      <span>Estimated Total</span>
                      <span className="text-[#FC8019]">{formatINR(cart.estimated_total)}</span>
                    </div>
                  </div>

                  {group.status === "ordered" ? (
                    <Link href="/orders" className="block">
                      <Button className="w-full" variant="secondary">
                        View Confirmed Group Order
                      </Button>
                    </Link>
                  ) : (
                    <Link href={`/checkout?groupId=${group.id}`} className="block">
                      <Button
                        className="w-full"
                        disabled={cart.items.length === 0 || group.status === "cancelled"}
                      >
                        <CreditCard className="h-4 w-4" />
                        Review Split &amp; Checkout
                      </Button>
                    </Link>
                  )}
                </Card>
              </div>
            </div>

            {/* QR Invite Modal */}
            {showQrModal && (
              <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
                <Card className="w-full max-w-sm p-6 text-center space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="font-display font-bold text-lg">Invite Friends</h3>
                    <button onClick={() => setShowQrModal(false)}>
                      <X className="h-5 w-5 text-slate-400" />
                    </button>
                  </div>
                  <img
                    src={group.qr_code_data_url}
                    alt="Group Invite QR Code"
                    className="mx-auto h-52 w-52 rounded-xl border border-slate-200 p-2 bg-white"
                  />
                  <div>
                    <p className="text-xs text-slate-500">Share invitation code or link</p>
                    <p className="font-mono text-2xl font-extrabold text-[#FC8019] mt-1">
                      {group.invitation_code}
                    </p>
                    <p className="text-[11px] text-slate-400 break-all mt-1">{group.invite_url}</p>
                  </div>
                  <Button onClick={copyCode} className="w-full">
                    {copied ? "Copied Code!" : "Copy Invite Code"}
                  </Button>
                </Card>
              </div>
            )}

            {/* Cancel Confirmation Dialog */}
            {showCancelConfirm && (
              <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
                <Card className="w-full max-w-sm p-6 space-y-4">
                  <h3 className="font-display font-bold text-lg">Cancel Group Order?</h3>
                  <p className="text-sm text-slate-500">
                    This will close &ldquo;{group.name}&rdquo; for all {group.member_count} members.
                  </p>
                  <div className="flex justify-end gap-2">
                    <Button variant="outline" size="sm" onClick={() => setShowCancelConfirm(false)}>
                      Keep Open
                    </Button>
                    <Button variant="danger" size="sm" onClick={cancelGroup}>
                      Confirm Cancel
                    </Button>
                  </div>
                </Card>
              </div>
            )}
          </div>
        )}
      </AppShell>
    </ProtectedRoute>
  );
}
