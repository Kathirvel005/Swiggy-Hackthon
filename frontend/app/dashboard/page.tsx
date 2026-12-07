"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Bot,
  Clock,
  Flame,
  History,
  PlusCircle,
  QrCode,
  ShoppingBag,
  Sparkles,
  Star,
  Store,
  Users,
  Wallet,
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { Badge, Button, Card, EmptyState, Skeleton, VegMark } from "@/components/ui";
import { apiRequest } from "@/services/api";
import { formatDateTime, formatINR } from "@/lib/utils";
import type { GroupSummary, MenuItem, Restaurant, User } from "@/types";

interface DashboardData {
  user: User;
  metrics: {
    total_orders: number;
    active_groups_count: number;
    total_spending: string | number;
    monthly_budget: string | number;
    available_budget: string | number;
  };
  active_groups: GroupSummary[];
  recent_groups: GroupSummary[];
  recent_orders: {
    id: string;
    order_number: string;
    status: string;
    total_amount: string | number;
    delivery_location: string;
    created_at: string;
  }[];
  recommended_restaurants: Restaurant[];
  popular_items: MenuItem[];
  recent_activities: {
    id: string;
    title: string;
    message: string;
    type: string;
    is_read: boolean;
    link_url?: string | null;
    created_at: string;
  }[];
}

export default function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<DashboardData>("/api/dashboard")
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load dashboard"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <ProtectedRoute>
      <AppShell>
        {loading ? (
          <div className="space-y-6">
            <Skeleton className="h-28 w-full" />
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <Skeleton className="h-28" />
              <Skeleton className="h-28" />
              <Skeleton className="h-28" />
              <Skeleton className="h-28" />
            </div>
            <Skeleton className="h-72 w-full" />
          </div>
        ) : error || !data ? (
          <Card className="p-8 text-center">
            <p className="text-red-600 font-semibold">{error || "Unable to load dashboard"}</p>
          </Card>
        ) : (
          <div className="space-y-8">
            {/* Welcome Header + Quick Actions */}
            <div className="rounded-3xl bg-gradient-to-r from-[#14213D] to-[#1E3056] text-white p-6 sm:p-8 shadow-card flex flex-col lg:flex-row lg:items-center justify-between gap-6">
              <div>
                <div className="flex flex-wrap items-center gap-2 mb-2">
                  <Badge variant="orange" className="bg-[#FC8019] text-white border-none">
                    <Sparkles className="h-3 w-3" />
                    {data.user.profile?.college_name || "Campus Member"}
                  </Badge>
                  <span className="text-xs text-slate-300">
                    Preference: {data.user.preference?.dietary_type?.toUpperCase() || "VEG"}
                  </span>
                </div>
                <h1 className="font-display text-2xl sm:text-3xl font-bold">
                  Welcome back, {data.user.full_name.split(" ")[0]}!
                </h1>
                <p className="text-sm text-slate-300 mt-1">
                  {data.user.profile?.hostel_or_area || "Ready to coordinate your next hostel group meal?"}
                </p>
              </div>

              <div className="flex flex-wrap gap-2.5">
                <Link href="/groups?action=create">
                  <Button size="sm">
                    <PlusCircle className="h-4 w-4" />
                    Create Group
                  </Button>
                </Link>
                <Link href="/groups?action=join">
                  <Button variant="outline" size="sm" className="bg-white/10 border-white/20 text-white hover:bg-white/20">
                    <QrCode className="h-4 w-4" />
                    Join Group
                  </Button>
                </Link>
                <Link href="/restaurants">
                  <Button variant="outline" size="sm" className="bg-white/10 border-white/20 text-white hover:bg-white/20">
                    <Store className="h-4 w-4" />
                    Restaurants
                  </Button>
                </Link>
                <Link href="/ai-assistant">
                  <Button variant="outline" size="sm" className="bg-white/10 border-white/20 text-white hover:bg-white/20">
                    <Bot className="h-4 w-4" />
                    BiteBot AI
                  </Button>
                </Link>
                <Link href="/orders">
                  <Button variant="outline" size="sm" className="bg-white/10 border-white/20 text-white hover:bg-white/20">
                    <History className="h-4 w-4" />
                    Orders
                  </Button>
                </Link>
              </div>
            </div>

            {/* KPI Metrics */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <Card className="p-5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Active Groups
                  </span>
                  <Users className="h-5 w-5 text-[#FC8019]" />
                </div>
                <p className="font-display text-3xl font-bold mt-2">
                  {data.metrics.active_groups_count}
                </p>
                <p className="text-xs text-slate-500 mt-1">Live ordering rooms</p>
              </Card>

              <Card className="p-5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Total Orders
                  </span>
                  <ShoppingBag className="h-5 w-5 text-[#14213D] dark:text-orange-400" />
                </div>
                <p className="font-display text-3xl font-bold mt-2">
                  {data.metrics.total_orders}
                </p>
                <p className="text-xs text-slate-500 mt-1">Completed &amp; active</p>
              </Card>

              <Card className="p-5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Total Spending
                  </span>
                  <Wallet className="h-5 w-5 text-emerald-500" />
                </div>
                <p className="font-display text-3xl font-bold mt-2">
                  {formatINR(data.metrics.total_spending)}
                </p>
                <p className="text-xs text-slate-500 mt-1">Your share across orders</p>
              </Card>

              <Card className="p-5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Available Budget
                  </span>
                  <Flame className="h-5 w-5 text-[#FC8019]" />
                </div>
                <p className="font-display text-3xl font-bold mt-2">
                  {formatINR(data.metrics.available_budget)}
                </p>
                <p className="text-xs text-slate-500 mt-1">
                  Of {formatINR(data.metrics.monthly_budget)} monthly cap
                </p>
              </Card>
            </div>

            {/* Active Groups + Recent Activity */}
            <div className="grid lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2 space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="font-display text-xl font-bold">Active &amp; Recent Group Orders</h2>
                  <Link href="/groups" className="text-sm font-semibold text-[#FC8019] hover:underline">
                    View all
                  </Link>
                </div>

                {data.recent_groups.length === 0 ? (
                  <EmptyState
                    icon={<Users className="h-6 w-6" />}
                    title="No group orders yet"
                    description="Create a new group room or join one with an invitation code."
                    action={
                      <Link href="/groups?action=create">
                        <Button>Create First Group</Button>
                      </Link>
                    }
                  />
                ) : (
                  <div className="grid sm:grid-cols-2 gap-4">
                    {data.recent_groups.map((grp) => (
                      <Card key={grp.id} className="p-5 food-card-hover flex flex-col justify-between">
                        <div>
                          <div className="flex items-start justify-between gap-2">
                            <h3 className="font-bold text-base text-[#14213D] dark:text-white">
                              {grp.name}
                            </h3>
                            <Badge variant={grp.status === "open" ? "success" : "default"}>
                              {grp.status}
                            </Badge>
                          </div>
                          <p className="text-xs text-slate-500 mt-1">
                            {grp.restaurant_name || "Flexible Restaurant"} · Code:{" "}
                            <span className="font-mono font-bold text-[#FC8019]">
                              {grp.invitation_code}
                            </span>
                          </p>
                          <div className="mt-4 flex items-center justify-between text-xs text-slate-600 dark:text-slate-300">
                            <span>{grp.member_count}/{grp.max_members} members</span>
                            <span>
                              Cart: <strong>{formatINR(grp.cart_subtotal)}</strong> / {formatINR(grp.total_budget)}
                            </span>
                          </div>
                        </div>

                        <Link href={`/group/${grp.id}`} className="mt-4">
                          <Button variant="outline" size="sm" className="w-full">
                            Open Group Room
                            <ArrowRight className="h-3.5 w-3.5" />
                          </Button>
                        </Link>
                      </Card>
                    ))}
                  </div>
                )}
              </div>

              {/* Recent Activities & Orders */}
              <div className="space-y-4">
                <h2 className="font-display text-xl font-bold">Recent Activity</h2>
                <Card className="p-4 space-y-3">
                  {data.recent_activities.length === 0 ? (
                    <p className="text-sm text-slate-500 py-4 text-center">No recent activity yet.</p>
                  ) : (
                    data.recent_activities.slice(0, 5).map((act) => (
                      <div
                        key={act.id}
                        className="pb-3 border-b last:border-b-0 last:pb-0 border-slate-100 dark:border-slate-800"
                      >
                        <p className="text-sm font-semibold text-[#14213D] dark:text-white">
                          {act.title}
                        </p>
                        <p className="text-xs text-slate-500 mt-0.5">{act.message}</p>
                        <p className="text-[11px] text-slate-400 mt-1 flex items-center gap-1">
                          <Clock className="h-3 w-3" />
                          {formatDateTime(act.created_at)}
                        </p>
                      </div>
                    ))
                  )}
                </Card>
              </div>
            </div>

            {/* Recommended Restaurants */}
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="font-display text-xl font-bold">Recommended Sample Restaurants</h2>
                  <p className="text-xs text-slate-500">
                    Tailored to your dietary preferences · Clearly labeled sample listings
                  </p>
                </div>
                <Link href="/restaurants" className="text-sm font-semibold text-[#FC8019] hover:underline">
                  Explore all 10
                </Link>
              </div>
              <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
                {data.recommended_restaurants.map((r) => (
                  <Link key={r.id} href={`/restaurants?restaurantId=${r.id}`}>
                    <Card className="overflow-hidden food-card-hover h-full">
                      <div className="h-36 relative">
                        <img src={r.image_url} alt={r.name} className="w-full h-full object-cover" />
                        <span className="absolute top-2.5 right-2.5 rounded-lg bg-white/95 px-2 py-0.5 text-xs font-bold text-[#14213D] inline-flex items-center gap-1">
                          <Star className="h-3.5 w-3.5 text-[#FC8019] fill-[#FC8019]" />
                          {r.rating}
                        </span>
                      </div>
                      <div className="p-4">
                        <h3 className="font-bold text-sm truncate">{r.name}</h3>
                        <p className="text-xs text-slate-500 mt-0.5">{r.cuisine_type}</p>
                        <div className="mt-2.5 flex items-center justify-between text-xs text-slate-600 dark:text-slate-300">
                          <span>{r.delivery_time_mins} mins</span>
                          <span>{formatINR(r.delivery_fee)} fee</span>
                        </div>
                      </div>
                    </Card>
                  </Link>
                ))}
              </div>
            </div>

            {/* Popular Food Items */}
            <div className="space-y-4">
              <h2 className="font-display text-xl font-bold">Popular Campus Picks</h2>
              <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
                {data.popular_items.map((item) => (
                  <Card key={item.id} className="p-4 flex items-center justify-between gap-3">
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <VegMark isVeg={item.is_veg} />
                        <h3 className="font-semibold text-sm truncate">{item.name}</h3>
                      </div>
                      <p className="text-xs text-slate-500 line-clamp-1 mt-1">{item.description}</p>
                      <p className="text-sm font-bold text-[#FC8019] mt-1.5">
                        {formatINR(item.price)}
                      </p>
                    </div>
                    <Link href={`/restaurants?restaurantId=${item.restaurant_id}`}>
                      <Button size="sm" variant="outline">
                        View
                      </Button>
                    </Link>
                  </Card>
                ))}
              </div>
            </div>
          </div>
        )}
      </AppShell>
    </ProtectedRoute>
  );
}
