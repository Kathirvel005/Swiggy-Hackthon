"use client";

import React, { useEffect, useState } from "react";
import { KeyRound, LogOut, MapPin, Plus, Save, Trash2, User as UserIcon } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { Badge, Button, Card } from "@/components/ui";
import { useAuth } from "@/hooks/useAuth";
import { useToast } from "@/hooks/useToast";
import { formatDateTime, formatINR } from "@/lib/utils";
import { apiRequest } from "@/services/api";
import type { Order, Restaurant } from "@/types";

interface AddressItem {
  id: string;
  label: string;
  street: string;
  hostel_block?: string | null;
  landmark?: string | null;
  city: string;
  pincode: string;
  is_default: boolean;
}

export default function ProfilePage() {
  const { user, refreshUser, logout } = useAuth();
  const { toast } = useToast();

  // Profile fields
  const [fullName, setFullName] = useState("");
  const [collegeName, setCollegeName] = useState("");
  const [phone, setPhone] = useState("");
  const [hostel, setHostel] = useState("");
  const [monthlyBudget, setMonthlyBudget] = useState("5000");
  const [notifyOrders, setNotifyOrders] = useState(true);
  const [notifyInvites, setNotifyInvites] = useState(true);
  const [notifyBudget, setNotifyBudget] = useState(true);

  // Preferences fields
  const [dietaryType, setDietaryType] = useState<"veg" | "non_veg" | "eggetarian" | "vegan">("veg");
  const [spiceLevel, setSpiceLevel] = useState<"mild" | "medium" | "spicy">("medium");
  const [allergiesText, setAllergiesText] = useState("");
  const [cuisinesText, setCuisinesText] = useState("");
  const [favRestaurantIds, setFavRestaurantIds] = useState<string[]>([]);

  // Password change
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");

  // Addresses, Restaurants, Orders
  const [addresses, setAddresses] = useState<AddressItem[]>([]);
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [newAddrLabel, setNewAddrLabel] = useState("Hostel Block");
  const [newAddrStreet, setNewAddrStreet] = useState("");

  useEffect(() => {
    if (!user) return;
    setFullName(user.full_name);
    setCollegeName(user.profile?.college_name || "");
    setPhone(user.profile?.phone_number || "");
    setHostel(user.profile?.hostel_or_area || "");
    setMonthlyBudget(String(user.profile?.monthly_budget || "5000"));
    setNotifyOrders(user.profile?.notify_order_updates ?? true);
    setNotifyInvites(user.profile?.notify_group_invites ?? true);
    setNotifyBudget(user.profile?.notify_budget_alerts ?? true);

    if (user.preference) {
      setDietaryType(user.preference.dietary_type);
      setSpiceLevel(user.preference.spice_level);
      setAllergiesText((user.preference.allergies || []).join(", "));
      setCuisinesText((user.preference.favorite_cuisines || []).join(", "));
      setFavRestaurantIds(user.preference.favorite_restaurant_ids || []);
    }

    Promise.all([
      apiRequest<AddressItem[]>("/api/users/addresses"),
      apiRequest<Restaurant[]>("/api/restaurants"),
      apiRequest<Order[]>("/api/orders"),
    ])
      .then(([addrs, rests, ords]) => {
        setAddresses(addrs);
        setRestaurants(rests);
        setOrders(ords);
      })
      .catch(() => {});
  }, [user]);

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest("/api/users/profile", {
        method: "PUT",
        body: JSON.stringify({
          full_name: fullName,
          college_name: collegeName,
          phone_number: phone || null,
          hostel_or_area: hostel || null,
          monthly_budget: Number(monthlyBudget) || 5000,
          notify_order_updates: notifyOrders,
          notify_group_invites: notifyInvites,
          notify_budget_alerts: notifyBudget,
        }),
      });
      await refreshUser();
      toast({ title: "Profile updated!", type: "success" });
    } catch (err: unknown) {
      toast({
        title: "Failed to save profile",
        description: err instanceof Error ? err.message : "Error",
        type: "error",
      });
    }
  };

  const savePreferences = async (e: React.FormEvent) => {
    e.preventDefault();
    const allergies = allergiesText
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    const cuisines = cuisinesText
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    try {
      await apiRequest("/api/users/preferences", {
        method: "PUT",
        body: JSON.stringify({
          dietary_type: dietaryType,
          spice_level: spiceLevel,
          allergies,
          favorite_cuisines: cuisines,
          favorite_restaurant_ids: favRestaurantIds,
        }),
      });
      await refreshUser();
      toast({ title: "Food preferences saved!", type: "success" });
    } catch (err: unknown) {
      toast({
        title: "Failed to save preferences",
        description: err instanceof Error ? err.message : "Error",
        type: "error",
      });
    }
  };

  const toggleFavRest = (id: string) => {
    setFavRestaurantIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const addAddress = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newAddrStreet.trim()) return;
    try {
      const created = await apiRequest<AddressItem>("/api/users/addresses", {
        method: "POST",
        body: JSON.stringify({
          label: newAddrLabel,
          street: newAddrStreet,
          is_default: addresses.length === 0,
        }),
      });
      setAddresses((prev) => [created, ...prev]);
      setNewAddrStreet("");
      toast({ title: "Address added", type: "success" });
    } catch (err: unknown) {
      toast({
        title: "Could not add address",
        description: err instanceof Error ? err.message : "Error",
        type: "error",
      });
    }
  };

  const deleteAddress = async (id: string) => {
    try {
      await apiRequest(`/api/users/addresses/${id}`, { method: "DELETE" });
      setAddresses((prev) => prev.filter((a) => a.id !== id));
    } catch {
      // ignore
    }
  };

  const changePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest("/api/auth/change-password", {
        method: "POST",
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      });
      setCurrentPassword("");
      setNewPassword("");
      toast({ title: "Password updated successfully", type: "success" });
    } catch (err: unknown) {
      toast({
        title: "Password update failed",
        description: err instanceof Error ? err.message : "Error",
        type: "error",
      });
    }
  };

  return (
    <ProtectedRoute>
      <AppShell>
        <div className="space-y-6 max-w-5xl mx-auto">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="h-12 w-12 rounded-2xl bg-[#FC8019] text-white flex items-center justify-center">
                <UserIcon className="h-6 w-6" />
              </div>
              <div>
                <h1 className="font-display text-2xl font-bold">{user?.full_name}</h1>
                <p className="text-xs text-slate-500">
                  {user?.email} · <span className="uppercase">{user?.role.replace("_", " ")}</span>
                </p>
              </div>
            </div>
            <Button variant="outline" size="sm" onClick={logout}>
              <LogOut className="h-4 w-4" />
              Sign Out
            </Button>
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            {/* Profile & Notification Settings */}
            <Card className="p-6">
              <h2 className="font-display font-bold text-lg mb-4">Profile &amp; Notifications</h2>
              <form onSubmit={saveProfile} className="space-y-3.5">
                <div>
                  <label className="block text-xs font-semibold mb-1">Full Name</label>
                  <input
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">College / Campus</label>
                  <input
                    value={collegeName}
                    onChange={(e) => setCollegeName(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                  />
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold mb-1">Phone</label>
                    <input
                      value={phone}
                      onChange={(e) => setPhone(e.target.value)}
                      className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold mb-1">Monthly Budget (₹)</label>
                    <input
                      type="number"
                      value={monthlyBudget}
                      onChange={(e) => setMonthlyBudget(e.target.value)}
                      className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">Hostel / Area</label>
                  <input
                    value={hostel}
                    onChange={(e) => setHostel(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                  />
                </div>

                <div className="pt-2 space-y-2 text-xs">
                  <label className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={notifyOrders}
                      onChange={(e) => setNotifyOrders(e.target.checked)}
                    />
                    <span>Notify me on group order updates</span>
                  </label>
                  <label className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={notifyInvites}
                      onChange={(e) => setNotifyInvites(e.target.checked)}
                    />
                    <span>Notify me on group invitations</span>
                  </label>
                  <label className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={notifyBudget}
                      onChange={(e) => setNotifyBudget(e.target.checked)}
                    />
                    <span>Alert me when approaching meal budget</span>
                  </label>
                </div>

                <Button type="submit" className="w-full">
                  <Save className="h-4 w-4" />
                  Save Profile
                </Button>
              </form>
            </Card>

            {/* Food Preferences & Favorite Restaurants */}
            <Card className="p-6">
              <h2 className="font-display font-bold text-lg mb-4">Food Preferences &amp; Dietary</h2>
              <form onSubmit={savePreferences} className="space-y-3.5">
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold mb-1">Dietary Type</label>
                    <select
                      value={dietaryType}
                      onChange={(e) =>
                        setDietaryType(e.target.value as "veg" | "non_veg" | "eggetarian" | "vegan")
                      }
                      className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                    >
                      <option value="veg">Vegetarian</option>
                      <option value="non_veg">Non-Vegetarian</option>
                      <option value="eggetarian">Eggetarian</option>
                      <option value="vegan">Vegan</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold mb-1">Spice Level</label>
                    <select
                      value={spiceLevel}
                      onChange={(e) => setSpiceLevel(e.target.value as "mild" | "medium" | "spicy")}
                      className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                    >
                      <option value="mild">Mild</option>
                      <option value="medium">Medium</option>
                      <option value="spicy">Spicy</option>
                    </select>
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold mb-1">Allergies (comma separated)</label>
                  <input
                    value={allergiesText}
                    onChange={(e) => setAllergiesText(e.target.value)}
                    placeholder="e.g. peanuts, dairy, gluten"
                    className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold mb-1">Favorite Cuisines</label>
                  <input
                    value={cuisinesText}
                    onChange={(e) => setCuisinesText(e.target.value)}
                    placeholder="e.g. Biryani, South Indian, Pizza"
                    className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold mb-1.5">Favorite Sample Restaurants</label>
                  <div className="flex flex-wrap gap-1.5 max-h-28 overflow-y-auto">
                    {restaurants.map((r) => {
                      const active = favRestaurantIds.includes(r.id);
                      return (
                        <button
                          key={r.id}
                          type="button"
                          onClick={() => toggleFavRest(r.id)}
                          className={`text-xs px-2.5 py-1 rounded-full border transition-colors ${
                            active
                              ? "bg-[#FC8019] text-white border-[#FC8019]"
                              : "border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300"
                          }`}
                        >
                          {r.name.replace(" (Sample)", "")}
                        </button>
                      );
                    })}
                  </div>
                </div>

                <Button type="submit" variant="secondary" className="w-full">
                  <Save className="h-4 w-4" />
                  Save Food Preferences
                </Button>
              </form>
            </Card>
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            {/* Saved Addresses */}
            <Card className="p-6 space-y-4">
              <div className="flex items-center gap-2">
                <MapPin className="h-5 w-5 text-[#FC8019]" />
                <h2 className="font-display font-bold text-lg">Saved Delivery Points</h2>
              </div>
              <form onSubmit={addAddress} className="flex gap-2">
                <input
                  value={newAddrLabel}
                  onChange={(e) => setNewAddrLabel(e.target.value)}
                  placeholder="Label"
                  className="w-28 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs"
                />
                <input
                  value={newAddrStreet}
                  onChange={(e) => setNewAddrStreet(e.target.value)}
                  placeholder="Hostel / Building drop location"
                  className="flex-1 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs"
                />
                <Button type="submit" size="sm">
                  <Plus className="h-4 w-4" />
                </Button>
              </form>

              <div className="space-y-2">
                {addresses.map((a) => (
                  <div
                    key={a.id}
                    className="rounded-xl bg-slate-50 dark:bg-slate-800/60 p-3 flex items-center justify-between text-xs"
                  >
                    <div>
                      <span className="font-bold">{a.label}</span> — {a.street}
                    </div>
                    <button
                      onClick={() => deleteAddress(a.id)}
                      className="text-red-500 hover:bg-red-50 p-1 rounded"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            </Card>

            {/* Password Change */}
            <Card className="p-6 space-y-4">
              <div className="flex items-center gap-2">
                <KeyRound className="h-5 w-5 text-[#FC8019]" />
                <h2 className="font-display font-bold text-lg">Change Password</h2>
              </div>
              <form onSubmit={changePassword} className="space-y-3">
                <input
                  type="password"
                  required
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  placeholder="Current password"
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                />
                <input
                  type="password"
                  required
                  minLength={6}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="New password (min 6 chars)"
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                />
                <Button type="submit" variant="outline" className="w-full">
                  Update Password
                </Button>
              </form>
            </Card>
          </div>

          {/* Order & Spending History */}
          <Card className="p-6 space-y-4">
            <h2 className="font-display font-bold text-lg">Order &amp; Spending History</h2>
            {orders.length === 0 ? (
              <p className="text-sm text-slate-500">No historical orders yet.</p>
            ) : (
              <div className="divide-y divide-slate-100 dark:divide-slate-800">
                {orders.map((o) => {
                  const myShare = o.allocations.find((a) => a.user_id === user?.id);
                  return (
                    <div key={o.id} className="py-3 flex flex-wrap items-center justify-between gap-2 text-sm">
                      <div>
                        <span className="font-mono font-bold">{o.order_number}</span> ·{" "}
                        <span>{o.restaurant_name || "Sample Kitchen"}</span>
                        <p className="text-xs text-slate-400">{formatDateTime(o.created_at)}</p>
                      </div>
                      <div className="flex items-center gap-3">
                        <Badge variant="default">{o.status}</Badge>
                        <span className="font-bold text-[#FC8019]">
                          Your Share: {formatINR(myShare ? myShare.final_amount : o.total_amount)}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </Card>
        </div>
      </AppShell>
    </ProtectedRoute>
  );
}
