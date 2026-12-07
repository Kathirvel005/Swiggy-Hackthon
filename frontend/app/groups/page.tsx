"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { ArrowRight, PlusCircle, QrCode, Users, X } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { Badge, Button, Card, EmptyState, Skeleton } from "@/components/ui";
import { useToast } from "@/hooks/useToast";
import { formatDateTime, formatINR } from "@/lib/utils";
import { apiRequest } from "@/services/api";
import type { GroupDetail, GroupSummary, Restaurant } from "@/types";

function GroupsContent() {
  const params = useSearchParams();
  const router = useRouter();
  const { toast } = useToast();

  const [groups, setGroups] = useState<GroupSummary[]>([]);
  const [restaurants, setRestaurants] = useState<Restaurant[]>([]);
  const [loading, setLoading] = useState(true);

  const [showCreate, setShowCreate] = useState(params.get("action") === "create");
  const [showJoin, setShowJoin] = useState(
    params.get("action") === "join" || Boolean(params.get("code"))
  );

  // Create form state
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [maxMembers, setMaxMembers] = useState("6");
  const [totalBudget, setTotalBudget] = useState("1200");
  const [indBudget, setIndBudget] = useState("300");
  const [deliveryLocation, setDeliveryLocation] = useState("Hostel Block B Lobby");
  const [restaurantId, setRestaurantId] = useState("");
  const [splitMethod, setSplitMethod] = useState<"proportional" | "equal">("proportional");
  const [deadline, setDeadline] = useState("");
  const [creating, setCreating] = useState(false);

  // Join form state
  const [inviteCode, setInviteCode] = useState(params.get("code") || "");
  const [dietaryNote, setDietaryNote] = useState("");
  const [joining, setJoining] = useState(false);

  const fetchAll = async () => {
    setLoading(true);
    try {
      const [gList, rList] = await Promise.all([
        apiRequest<GroupSummary[]>("/api/groups"),
        apiRequest<Restaurant[]>("/api/restaurants"),
      ]);
      setGroups(gList);
      setRestaurants(rList);
    } catch (err: unknown) {
      toast({
        title: "Failed to load groups",
        description: err instanceof Error ? err.message : "Error",
        type: "error",
      });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleCreateGroup = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    try {
      const created = await apiRequest<GroupDetail>("/api/groups", {
        method: "POST",
        body: JSON.stringify({
          name,
          description: description || undefined,
          max_members: Number(maxMembers) || 6,
          total_budget: Number(totalBudget) || 1000,
          individual_budget_limit: indBudget ? Number(indBudget) : undefined,
          delivery_location: deliveryLocation,
          restaurant_id: restaurantId || undefined,
          split_method: splitMethod,
          order_deadline: deadline ? new Date(deadline).toISOString() : undefined,
        }),
      });
      toast({
        title: "Group Created!",
        description: `Invitation code: ${created.invitation_code}`,
        type: "success",
      });
      setShowCreate(false);
      router.push(`/group/${created.id}`);
    } catch (err: unknown) {
      toast({
        title: "Could not create group",
        description: err instanceof Error ? err.message : "Validation error",
        type: "error",
      });
    } finally {
      setCreating(false);
    }
  };

  const handleJoinGroup = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inviteCode.trim()) return;
    setJoining(true);
    try {
      const joined = await apiRequest<GroupDetail>("/api/groups/join", {
        method: "POST",
        body: JSON.stringify({
          invitation_code: inviteCode.trim().toUpperCase(),
          dietary_note: dietaryNote || undefined,
        }),
      });
      toast({
        title: `Joined ${joined.name}!`,
        type: "success",
      });
      setShowJoin(false);
      router.push(`/group/${joined.id}`);
    } catch (err: unknown) {
      toast({
        title: "Could not join group",
        description: err instanceof Error ? err.message : "Invalid invitation code",
        type: "error",
      });
    } finally {
      setJoining(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold">Group Order Rooms</h1>
          <p className="text-sm text-slate-500 mt-1">
            Create a room, share the invite code or QR, and build your shared cart live.
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Button variant="outline" onClick={() => setShowJoin(true)}>
            <QrCode className="h-4 w-4" />
            Join with Code
          </Button>
          <Button onClick={() => setShowCreate(true)}>
            <PlusCircle className="h-4 w-4" />
            Create Group Order
          </Button>
        </div>
      </div>

      {/* Create Group Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <Card className="w-full max-w-lg p-6 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-display text-xl font-bold">Create Group Order</h2>
              <button onClick={() => setShowCreate(false)}>
                <X className="h-5 w-5 text-slate-400" />
              </button>
            </div>
            <form onSubmit={handleCreateGroup} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold mb-1">Group Name</label>
                <input
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Hostel Wing 4 Midnight Feast"
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3.5 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Description (Optional)</label>
                <input
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Pizza & Biryani before project demo"
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3.5 py-2 text-sm"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold mb-1">Total Budget (₹)</label>
                  <input
                    required
                    type="number"
                    min="50"
                    value={totalBudget}
                    onChange={(e) => setTotalBudget(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3.5 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">Individual Cap (₹)</label>
                  <input
                    type="number"
                    min="50"
                    value={indBudget}
                    onChange={(e) => setIndBudget(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3.5 py-2 text-sm"
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold mb-1">Max Members</label>
                  <input
                    type="number"
                    min="2"
                    max="50"
                    value={maxMembers}
                    onChange={(e) => setMaxMembers(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3.5 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">Bill Split Method</label>
                  <select
                    value={splitMethod}
                    onChange={(e) => setSplitMethod(e.target.value as "proportional" | "equal")}
                    className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                  >
                    <option value="proportional">Proportional Charges</option>
                    <option value="equal">Equal Shared Charges</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Restaurant (Optional / Flexible)</label>
                <select
                  value={restaurantId}
                  onChange={(e) => setRestaurantId(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                >
                  <option value="">Flexible Restaurant Mode (Pick later or use AI)</option>
                  {restaurants.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.name} — {r.cuisine_type}
                    </option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold mb-1">Delivery Location</label>
                  <input
                    required
                    value={deliveryLocation}
                    onChange={(e) => setDeliveryLocation(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3.5 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">Order Deadline (Optional)</label>
                  <input
                    type="datetime-local"
                    value={deadline}
                    onChange={(e) => setDeadline(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
                  />
                </div>
              </div>

              <Button type="submit" disabled={creating} className="w-full">
                {creating ? "Creating Room..." : "Create Group & Generate Invite Code"}
              </Button>
            </form>
          </Card>
        </div>
      )}

      {/* Join Group Modal */}
      {showJoin && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <Card className="w-full max-w-md p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-display text-xl font-bold">Join a Group Order</h2>
              <button onClick={() => setShowJoin(false)}>
                <X className="h-5 w-5 text-slate-400" />
              </button>
            </div>
            <form onSubmit={handleJoinGroup} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold mb-1">Invitation Code</label>
                <input
                  required
                  value={inviteCode}
                  onChange={(e) => setInviteCode(e.target.value.toUpperCase())}
                  placeholder="e.g. CAMPUS24"
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3.5 py-2.5 text-sm font-mono uppercase tracking-widest"
                />
                <p className="text-[11px] text-slate-400 mt-1">
                  Tip: Try seeded demo code <code className="font-mono font-bold">CAMPUS24</code>
                </p>
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Dietary Note (Optional)</label>
                <input
                  value={dietaryNote}
                  onChange={(e) => setDietaryNote(e.target.value)}
                  placeholder="e.g. Veg only, mild spice"
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3.5 py-2 text-sm"
                />
              </div>
              <Button type="submit" disabled={joining} className="w-full">
                {joining ? "Joining..." : "Join Group Room"}
              </Button>
            </form>
          </Card>
        </div>
      )}

      {/* Groups List */}
      {loading ? (
        <div className="grid md:grid-cols-2 gap-4">
          <Skeleton className="h-44" />
          <Skeleton className="h-44" />
        </div>
      ) : groups.length === 0 ? (
        <EmptyState
          icon={<Users className="h-6 w-6" />}
          title="You are not in any groups yet"
          description="Create a new ordering room or join an active room with code CAMPUS24."
          action={
            <div className="flex gap-3">
              <Button variant="outline" onClick={() => setShowJoin(true)}>
                Join Group
              </Button>
              <Button onClick={() => setShowCreate(true)}>Create Group</Button>
            </div>
          }
        />
      ) : (
        <div className="grid md:grid-cols-2 gap-5">
          {groups.map((g) => (
            <Card key={g.id} className="p-6 food-card-hover flex flex-col justify-between">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="font-display font-bold text-lg text-[#14213D] dark:text-white">
                      {g.name}
                    </h3>
                    <p className="text-xs text-slate-500 mt-0.5">
                      {g.restaurant_name || "Flexible Restaurant"} · {g.delivery_location}
                    </p>
                  </div>
                  <Badge
                    variant={
                      g.status === "open"
                        ? "success"
                        : g.status === "ordered"
                        ? "orange"
                        : "default"
                    }
                  >
                    {g.status}
                  </Badge>
                </div>

                <div className="grid grid-cols-3 gap-2 mt-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 p-3 text-center">
                  <div>
                    <p className="text-[11px] text-slate-400">Invite Code</p>
                    <p className="font-mono text-sm font-bold text-[#FC8019]">{g.invitation_code}</p>
                  </div>
                  <div>
                    <p className="text-[11px] text-slate-400">Members</p>
                    <p className="text-sm font-bold">
                      {g.member_count}/{g.max_members}
                    </p>
                  </div>
                  <div>
                    <p className="text-[11px] text-slate-400">Budget Left</p>
                    <p className="text-sm font-bold text-emerald-600">
                      {formatINR(g.remaining_budget)}
                    </p>
                  </div>
                </div>

                {g.order_deadline && (
                  <p className="text-xs text-slate-400 mt-3">
                    Deadline: {formatDateTime(g.order_deadline)}
                  </p>
                )}
              </div>

              <div className="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
                <span className="text-xs text-slate-500">
                  Cart Subtotal: <strong>{formatINR(g.cart_subtotal)}</strong>
                </span>
                <Link href={`/group/${g.id}`}>
                  <Button size="sm">
                    Enter Room
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Button>
                </Link>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

export default function GroupsPage() {
  return (
    <ProtectedRoute>
      <AppShell>
        <Suspense fallback={<Skeleton className="h-96" />}>
          <GroupsContent />
        </Suspense>
      </AppShell>
    </ProtectedRoute>
  );
}
