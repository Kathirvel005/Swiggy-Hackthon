"use client";

import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Plus, ShieldCheck, Store, Users } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { Badge, Button, Card, Skeleton } from "@/components/ui";
import { useToast } from "@/hooks/useToast";
import { formatINR } from "@/lib/utils";
import { apiRequest } from "@/services/api";
import type { Restaurant, User } from "@/types";

interface AdminOverview {
  metrics: {
    total_users: number;
    total_groups: number;
    total_orders: number;
    total_restaurants: number;
    total_menu_items: number;
    total_simulated_order_value: string | number;
  };
  popular_categories: { category: string; items: number }[];
  order_analytics: { status: string; count: number }[];
  revenue_by_restaurant: { restaurant: string; value: number }[];
}

const COLORS = ["#FC8019", "#14213D", "#10B981", "#6366F1", "#F59E0B", "#EC4899"];

export default function AdminPage() {
  const { toast } = useToast();
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [loading, setLoading] = useState(true);

  // Add sample restaurant form
  const [rName, setRName] = useState("");
  const [rCuisine, setRCuisine] = useState("North Indian");
  const [rDesc, setRDesc] = useState("");
  const [rFee, setRFee] = useState("25");

  // Add menu item form
  const [mRestId, setMRestId] = useState("");
  const [mName, setMName] = useState("");
  const [mDesc, setMDesc] = useState("");
  const [mPrice, setMPrice] = useState("149");
  const [mVeg, setMVeg] = useState(true);

  const loadData = async () => {
    try {
      const [ov, us, rs] = await Promise.all([
        apiRequest<AdminOverview>("/api/admin/overview"),
        apiRequest<User[]>("/api/admin/users"),
        apiRequest<Restaurant[]>("/api/restaurants"),
      ]);
      setOverview(ov);
      setUsers(us);
      setRestaurants(rs);
      if (!mRestId && rs.length > 0) setMRestId(rs[0].id);
    } catch (err: unknown) {
      toast({
        title: "Admin load failed",
        description: err instanceof Error ? err.message : "Unauthorized",
        type: "error",
      });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const toggleUserActive = async (u: User) => {
    try {
      const updated = await apiRequest<User>(`/api/admin/users/${u.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_active: !u.is_active }),
      });
      setUsers((prev) => prev.map((x) => (x.id === u.id ? updated : x)));
      toast({ title: `Updated ${u.full_name}`, type: "success" });
    } catch (err: unknown) {
      toast({
        title: "Update failed",
        description: err instanceof Error ? err.message : "Error",
        type: "error",
      });
    }
  };

  const createSampleRestaurant = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest("/api/admin/restaurants", {
        method: "POST",
        body: JSON.stringify({
          name: rName.includes("(Sample)") ? rName : `${rName} (Sample)`,
          cuisine_type: rCuisine,
          description: rDesc,
          delivery_fee: Number(rFee) || 25,
        }),
      });
      setRName("");
      setRDesc("");
      toast({ title: "Sample restaurant added!", type: "success" });
      loadData();
    } catch (err: unknown) {
      toast({
        title: "Failed to add restaurant",
        description: err instanceof Error ? err.message : "Error",
        type: "error",
      });
    }
  };

  const createMenuItem = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest("/api/admin/menu-items", {
        method: "POST",
        body: JSON.stringify({
          restaurant_id: mRestId,
          name: mName,
          description: mDesc,
          price: Number(mPrice) || 149,
          is_veg: mVeg,
          dietary_type: mVeg ? "veg" : "non_veg",
        }),
      });
      setMName("");
      setMDesc("");
      toast({ title: "Menu item added!", type: "success" });
      loadData();
    } catch (err: unknown) {
      toast({
        title: "Failed to add menu item",
        description: err instanceof Error ? err.message : "Error",
        type: "error",
      });
    }
  };

  return (
    <ProtectedRoute requireAdmin>
      <AppShell>
        {loading || !overview ? (
          <div className="space-y-4">
            <Skeleton className="h-28" />
            <Skeleton className="h-80" />
          </div>
        ) : (
          <div className="space-y-6">
            <div className="flex items-center gap-3">
              <div className="h-11 w-11 rounded-2xl bg-[#14213D] text-[#FC8019] flex items-center justify-center">
                <ShieldCheck className="h-6 w-6" />
              </div>
              <div>
                <h1 className="font-display text-2xl sm:text-3xl font-bold">
                  Platform Admin Console
                </h1>
                <p className="text-sm text-slate-500">
                  Analytics, user governance, and sample restaurant/menu catalog management.
                </p>
              </div>
            </div>

            {/* KPI Cards */}
            <div className="grid grid-cols-2 lg:grid-cols-6 gap-4">
              {[
                ["Users", overview.metrics.total_users],
                ["Groups", overview.metrics.total_groups],
                ["Orders", overview.metrics.total_orders],
                ["Restaurants", overview.metrics.total_restaurants],
                ["Menu Items", overview.metrics.total_menu_items],
                ["Simulated Value", formatINR(overview.metrics.total_simulated_order_value)],
              ].map(([label, val]) => (
                <Card key={String(label)} className="p-4">
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                    {label}
                  </p>
                  <p className="font-display text-2xl font-bold mt-1 text-[#14213D] dark:text-white">
                    {val}
                  </p>
                </Card>
              ))}
            </div>

            {/* Recharts Analytics */}
            <div className="grid lg:grid-cols-2 gap-6">
              <Card className="p-6">
                <h2 className="font-display font-bold text-lg mb-4">
                  Menu Items by Food Category
                </h2>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={overview.popular_categories}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="items" fill="#FC8019" radius={[8, 8, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>

              <Card className="p-6">
                <h2 className="font-display font-bold text-lg mb-4">
                  Order Status Distribution
                </h2>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={overview.order_analytics}
                        dataKey="count"
                        nameKey="status"
                        cx="50%"
                        cy="50%"
                        outerRadius={85}
                        label
                      >
                        {overview.order_analytics.map((_, idx) => (
                          <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              </Card>
            </div>

            {/* Restaurant & Menu Management */}
            <div className="grid lg:grid-cols-2 gap-6">
              <Card className="p-6 space-y-4">
                <div className="flex items-center gap-2">
                  <Store className="h-5 w-5 text-[#FC8019]" />
                  <h2 className="font-display font-bold text-lg">Add Sample Restaurant</h2>
                </div>
                <form onSubmit={createSampleRestaurant} className="space-y-3">
                  <input
                    required
                    value={rName}
                    onChange={(e) => setRName(e.target.value)}
                    placeholder="Restaurant name"
                    className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                  />
                  <div className="grid grid-cols-2 gap-3">
                    <input
                      required
                      value={rCuisine}
                      onChange={(e) => setRCuisine(e.target.value)}
                      placeholder="Cuisine type"
                      className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                    />
                    <input
                      type="number"
                      value={rFee}
                      onChange={(e) => setRFee(e.target.value)}
                      placeholder="Delivery fee"
                      className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                    />
                  </div>
                  <input
                    required
                    value={rDesc}
                    onChange={(e) => setRDesc(e.target.value)}
                    placeholder="Short description"
                    className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                  />
                  <Button type="submit" size="sm">
                    <Plus className="h-4 w-4" />
                    Add Restaurant
                  </Button>
                </form>
              </Card>

              <Card className="p-6 space-y-4">
                <div className="flex items-center gap-2">
                  <Plus className="h-5 w-5 text-[#FC8019]" />
                  <h2 className="font-display font-bold text-lg">Add Menu Item</h2>
                </div>
                <form onSubmit={createMenuItem} className="space-y-3">
                  <select
                    value={mRestId}
                    onChange={(e) => setMRestId(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                  >
                    {restaurants.map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.name}
                      </option>
                    ))}
                  </select>
                  <div className="grid grid-cols-2 gap-3">
                    <input
                      required
                      value={mName}
                      onChange={(e) => setMName(e.target.value)}
                      placeholder="Dish name"
                      className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                    />
                    <input
                      required
                      type="number"
                      value={mPrice}
                      onChange={(e) => setMPrice(e.target.value)}
                      placeholder="Price (₹)"
                      className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                    />
                  </div>
                  <input
                    required
                    value={mDesc}
                    onChange={(e) => setMDesc(e.target.value)}
                    placeholder="Dish description"
                    className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                  />
                  <div className="flex items-center justify-between">
                    <label className="text-xs flex items-center gap-2">
                      <input
                        type="checkbox"
                        checked={mVeg}
                        onChange={(e) => setMVeg(e.target.checked)}
                      />
                      <span>Vegetarian Dish</span>
                    </label>
                    <Button type="submit" size="sm">
                      <Plus className="h-4 w-4" />
                      Add Dish
                    </Button>
                  </div>
                </form>
              </Card>
            </div>

            {/* User Management */}
            <Card className="p-6 space-y-4">
              <div className="flex items-center gap-2">
                <Users className="h-5 w-5 text-[#FC8019]" />
                <h2 className="font-display font-bold text-lg">User Management ({users.length})</h2>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-xs text-slate-400 border-b border-slate-100 dark:border-slate-800">
                      <th className="pb-2">Name</th>
                      <th className="pb-2">Email</th>
                      <th className="pb-2">Role</th>
                      <th className="pb-2">Status</th>
                      <th className="pb-2 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {users.map((u) => (
                      <tr key={u.id}>
                        <td className="py-2.5 font-semibold">{u.full_name}</td>
                        <td className="py-2.5 text-slate-500">{u.email}</td>
                        <td className="py-2.5">
                          <Badge variant={u.role === "platform_admin" ? "orange" : "default"}>
                            {u.role}
                          </Badge>
                        </td>
                        <td className="py-2.5">
                          <Badge variant={u.is_active ? "success" : "danger"}>
                            {u.is_active ? "Active" : "Disabled"}
                          </Badge>
                        </td>
                        <td className="py-2.5 text-right">
                          {u.role !== "platform_admin" && (
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => toggleUserActive(u)}
                            >
                              {u.is_active ? "Disable" : "Enable"}
                            </Button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        )}
      </AppShell>
    </ProtectedRoute>
  );
}
