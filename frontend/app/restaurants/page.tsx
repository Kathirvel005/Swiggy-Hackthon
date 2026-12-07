"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Clock, Filter, Plus, Search, Sparkles, Star, Store, X } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { Badge, Button, Card, EmptyState, Skeleton, VegMark } from "@/components/ui";
import { useToast } from "@/hooks/useToast";
import { formatINR } from "@/lib/utils";
import { apiRequest } from "@/services/api";
import type { GroupSummary, MenuItem, Restaurant, RestaurantDetail } from "@/types";

function RestaurantsContent() {
  const params = useSearchParams();
  const initialRestId = params.get("restaurantId");
  const { toast } = useToast();

  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [groups, setGroups] = useState<GroupSummary[]>([]);
  const [selectedGroupId, setSelectedGroupId] = useState<string>("");
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState("");
  const [cuisine, setCuisine] = useState("all");
  const [vegOnly, setVegOnly] = useState(false);
  const [maxPrice, setMaxPrice] = useState<string>("");

  const [activeRestaurant, setActiveRestaurant] = useState<RestaurantDetail | null>(null);
  const [loadingMenu, setLoadingMenu] = useState(false);
  const [addingItemId, setAddingItemId] = useState<string | null>(null);

  const loadRestaurants = async () => {
    setLoading(true);
    try {
      const qs = new URLSearchParams();
      if (search.trim()) qs.set("search", search.trim());
      if (cuisine !== "all") qs.set("cuisine", cuisine);
      if (vegOnly) qs.set("veg_only", "true");
      if (maxPrice) qs.set("max_item_price", maxPrice);
      const data = await apiRequest<Restaurant[]>(`/api/restaurants?${qs.toString()}`);
      setRestaurants(data);
    } catch (err: unknown) {
      toast({
        title: "Failed to load restaurants",
        description: err instanceof Error ? err.message : "Server error",
        type: "error",
      });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRestaurants();
    apiRequest<GroupSummary[]>("/api/groups")
      .then((grps) => {
        const open = grps.filter((g) => g.status === "open" && !g.is_locked);
        setGroups(open);
        if (open.length > 0) setSelectedGroupId(open[0].id);
      })
      .catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (initialRestId) {
      openRestaurantMenu(initialRestId);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialRestId]);

  const openRestaurantMenu = async (id: string) => {
    setLoadingMenu(true);
    try {
      const qs = new URLSearchParams();
      if (vegOnly) qs.set("veg_only", "true");
      if (maxPrice) qs.set("max_price", maxPrice);
      const detail = await apiRequest<RestaurantDetail>(
        `/api/restaurants/${id}?${qs.toString()}`
      );
      setActiveRestaurant(detail);
    } catch (err: unknown) {
      toast({
        title: "Could not open menu",
        description: err instanceof Error ? err.message : "Error loading menu",
        type: "error",
      });
    } finally {
      setLoadingMenu(false);
    }
  };

  const addToPersonalCart = async (item: MenuItem) => {
    if (!selectedGroupId) {
      toast({
        title: "Select or create a group first",
        description: "Join or create a group order before adding items to your cart.",
        type: "info",
      });
      return;
    }
    setAddingItemId(item.id);
    try {
      await apiRequest(`/api/groups/${selectedGroupId}/cart/items`, {
        method: "POST",
        body: JSON.stringify({ menu_item_id: item.id, quantity: 1 }),
      });
      toast({
        title: "Added to your group cart!",
        description: `${item.name} (${formatINR(item.price)})`,
        type: "success",
      });
    } catch (err: unknown) {
      toast({
        title: "Could not add item",
        description: err instanceof Error ? err.message : "Action failed",
        type: "error",
      });
    } finally {
      setAddingItemId(null);
    }
  };

  const cuisines = [
    "all",
    "Biryani",
    "Healthy Bowls",
    "Pizza & Italian",
    "South Indian",
    "Chinese & Asian",
    "North Indian",
    "Burgers & Fast Food",
    "Rolls & Street Food",
    "Coastal & South",
    "Desserts & Beverages",
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="font-display text-2xl sm:text-3xl font-bold">
              Sample Campus Restaurants
            </h1>
            <Badge variant="orange">Sample Data</Badge>
          </div>
          <p className="text-sm text-slate-500 mt-1">
            Browse 10 curated sample restaurants and 60 menu items. Sample prices are for demo ordering only.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <label className="text-xs font-semibold text-slate-500">Adding to Group:</label>
          <select
            value={selectedGroupId}
            onChange={(e) => setSelectedGroupId(e.target.value)}
            className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-2 text-xs font-semibold"
          >
            {groups.length === 0 ? (
              <option value="">No open groups</option>
            ) : (
              groups.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.name} ({g.invitation_code})
                </option>
              ))
            )}
          </select>
        </div>
      </div>

      {/* Filters */}
      <Card className="p-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 items-center">
          <div className="lg:col-span-2 relative">
            <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-3" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search restaurants or cuisines..."
              className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 pl-10 pr-3.5 py-2 text-sm outline-none focus:border-[#FC8019]"
            />
          </div>

          <select
            value={cuisine}
            onChange={(e) => setCuisine(e.target.value)}
            className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          >
            {cuisines.map((c) => (
              <option key={c} value={c}>
                {c === "all" ? "All Cuisines" : c}
              </option>
            ))}
          </select>

          <select
            value={maxPrice}
            onChange={(e) => setMaxPrice(e.target.value)}
            className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          >
            <option value="">Any Item Price</option>
            <option value="150">Items under ₹150</option>
            <option value="200">Items under ₹200</option>
            <option value="250">Items under ₹250</option>
          </select>

          <div className="flex items-center justify-between gap-2">
            <label className="inline-flex items-center gap-2 text-sm font-medium cursor-pointer">
              <input
                type="checkbox"
                checked={vegOnly}
                onChange={(e) => setVegOnly(e.target.checked)}
                className="rounded border-slate-300 text-emerald-600 focus:ring-emerald-500"
              />
              <span>Pure Veg</span>
            </label>
            <Button size="sm" onClick={loadRestaurants}>
              <Filter className="h-3.5 w-3.5" />
              Apply
            </Button>
          </div>
        </div>
      </Card>

      {/* Restaurants Grid */}
      {loading ? (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {Array.from({ length: 6 }).map((_, idx) => (
            <Skeleton key={idx} className="h-64" />
          ))}
        </div>
      ) : restaurants.length === 0 ? (
        <EmptyState
          icon={<Store className="h-6 w-6" />}
          title="No restaurants matched your filters"
          description="Try clearing the search query or relaxing the price/veg filter."
          action={
            <Button
              variant="outline"
              onClick={() => {
                setSearch("");
                setCuisine("all");
                setVegOnly(false);
                setMaxPrice("");
              }}
            >
              Reset Filters
            </Button>
          }
        />
      ) : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {restaurants.map((r) => (
            <Card key={r.id} className="overflow-hidden food-card-hover flex flex-col">
              <div className="h-44 relative">
                <img src={r.image_url} alt={r.name} className="w-full h-full object-cover" />
                <div className="absolute top-3 left-3 flex gap-1.5">
                  {r.is_veg_only && <Badge variant="veg">Pure Veg</Badge>}
                  <Badge variant="navy">{r.discount_percent}% OFF above ₹{r.min_discount_order}</Badge>
                </div>
                <span className="absolute bottom-3 right-3 rounded-lg bg-white/95 px-2.5 py-1 text-xs font-bold text-[#14213D] inline-flex items-center gap-1 shadow">
                  <Star className="h-3.5 w-3.5 text-[#FC8019] fill-[#FC8019]" />
                  {r.rating} ({r.rating_count})
                </span>
              </div>

              <div className="p-5 flex-1 flex flex-col justify-between">
                <div>
                  <h3 className="font-display font-bold text-lg text-[#14213D] dark:text-white">
                    {r.name}
                  </h3>
                  <p className="text-xs font-semibold text-[#FC8019] mt-0.5">{r.cuisine_type}</p>
                  <p className="text-xs text-slate-500 mt-2 line-clamp-2">{r.description}</p>
                </div>

                <div className="mt-4 pt-4 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
                  <div className="text-xs text-slate-500 flex items-center gap-3">
                    <span className="inline-flex items-center gap-1">
                      <Clock className="h-3.5 w-3.5" />
                      {r.delivery_time_mins} min
                    </span>
                    <span>Fee {formatINR(r.delivery_fee)}</span>
                  </div>
                  <Button size="sm" onClick={() => openRestaurantMenu(r.id)}>
                    Browse Menu
                  </Button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Restaurant Menu Drawer/Modal */}
      {(activeRestaurant || loadingMenu) && (
        <div className="fixed inset-0 z-50 bg-black/50 flex justify-end">
          <div className="w-full max-w-2xl bg-white dark:bg-slate-900 h-full overflow-y-auto shadow-2xl p-6 space-y-6">
            {loadingMenu || !activeRestaurant ? (
              <div className="space-y-4">
                <Skeleton className="h-40 w-full" />
                <Skeleton className="h-24 w-full" />
                <Skeleton className="h-24 w-full" />
              </div>
            ) : (
              <>
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <Badge variant="orange">Sample Menu</Badge>
                    <h2 className="font-display text-2xl font-bold mt-1">{activeRestaurant.name}</h2>
                    <p className="text-xs text-slate-500 mt-1">
                      {activeRestaurant.cuisine_type} · {activeRestaurant.address_text} · Delivery{" "}
                      {formatINR(activeRestaurant.delivery_fee)} · {activeRestaurant.discount_percent}% off orders ≥{" "}
                      {formatINR(activeRestaurant.min_discount_order)}
                    </p>
                  </div>
                  <button
                    onClick={() => setActiveRestaurant(null)}
                    className="p-2 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800"
                  >
                    <X className="h-5 w-5" />
                  </button>
                </div>

                <div className="space-y-6">
                  {activeRestaurant.categories.map((cat) => (
                    <div key={cat.id} className="space-y-3">
                      <h3 className="font-display font-bold text-base text-[#14213D] dark:text-white border-b border-slate-100 dark:border-slate-800 pb-2">
                        {cat.name} ({cat.items.length})
                      </h3>
                      {cat.items.length === 0 ? (
                        <p className="text-xs text-slate-400">No items match current filters.</p>
                      ) : (
                        <div className="space-y-3">
                          {cat.items.map((item) => (
                            <div
                              key={item.id}
                              className="rounded-xl border border-slate-100 dark:border-slate-800 p-4 flex items-start justify-between gap-4 hover:border-orange-200 transition-colors"
                            >
                              <div className="space-y-1">
                                <div className="flex items-center gap-2 flex-wrap">
                                  <VegMark isVeg={item.is_veg} />
                                  <span className="font-semibold text-sm">{item.name}</span>
                                  {item.is_bestseller && (
                                    <Badge variant="orange">
                                      <Sparkles className="h-3 w-3" /> Bestseller
                                    </Badge>
                                  )}
                                </div>
                                <p className="text-xs text-slate-500">{item.description}</p>
                                <div className="flex items-center gap-3 pt-1 text-xs">
                                  <span className="font-bold text-sm text-[#14213D] dark:text-white">
                                    {formatINR(item.price)}
                                  </span>
                                  {item.original_price && (
                                    <span className="line-through text-slate-400">
                                      {formatINR(item.original_price)}
                                    </span>
                                  )}
                                  <span className="text-slate-400 capitalize">
                                    Spice: {item.spice_level}
                                  </span>
                                  {item.allergens.length > 0 && (
                                    <span className="text-amber-600">
                                      Allergens: {item.allergens.join(", ")}
                                    </span>
                                  )}
                                </div>
                              </div>

                              <Button
                                size="sm"
                                disabled={!item.is_available || addingItemId === item.id}
                                onClick={() => addToPersonalCart(item)}
                              >
                                <Plus className="h-3.5 w-3.5" />
                                {addingItemId === item.id ? "Adding..." : "Add"}
                              </Button>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default function RestaurantsPage() {
  return (
    <ProtectedRoute>
      <AppShell>
        <Suspense fallback={<Skeleton className="h-96" />}>
          <RestaurantsContent />
        </Suspense>
      </AppShell>
    </ProtectedRoute>
  );
}
