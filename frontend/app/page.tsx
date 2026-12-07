"use client";

import React from "react";
import Link from "next/link";
import {
  ArrowRight,
  Bot,
  Calculator,
  CheckCircle2,
  QrCode,
  ShieldCheck,
  Sparkles,
  Users,
  Wallet,
  Zap,
} from "lucide-react";
import { GroupBiteLogo } from "@/components/GroupBiteLogo";
import { Badge, Button, Card } from "@/components/ui";
import { useAuth } from "@/hooks/useAuth";

export default function LandingPage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-[#F8F9FC] text-[#14213D]">
      {/* Top Navbar */}
      <header className="sticky top-0 z-40 bg-white/90 backdrop-blur border-b border-slate-200/70">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Link href="/">
            <GroupBiteLogo />
          </Link>
          <nav className="hidden md:flex items-center gap-7 text-sm font-medium text-slate-600">
            <a href="#how-it-works" className="hover:text-[#FC8019] transition-colors">
              How It Works
            </a>
            <a href="#features" className="hover:text-[#FC8019] transition-colors">
              Features
            </a>
            <a href="#ai-engine" className="hover:text-[#FC8019] transition-colors">
              BiteBot AI
            </a>
            <Link href="/restaurants" className="hover:text-[#FC8019] transition-colors">
              Sample Menus
            </Link>
          </nav>
          <div className="flex items-center gap-2.5">
            {user ? (
              <Link href="/dashboard">
                <Button size="sm">
                  Go to Dashboard
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
            ) : (
              <>
                <Link href="/login">
                  <Button variant="ghost" size="sm">
                    Sign In
                  </Button>
                </Link>
                <Link href="/register">
                  <Button size="sm">Get Started</Button>
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden pt-14 pb-20 lg:pt-20 lg:pb-28">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid lg:grid-cols-2 gap-12 items-center">
          <div className="space-y-6">
            <Badge variant="orange" className="px-3 py-1 text-xs font-semibold">
              <Sparkles className="h-3.5 w-3.5" />
              Eat Together. Pay Separately. Order Smarter.
            </Badge>
            <h1 className="font-display text-4xl sm:text-5xl lg:text-[3.4rem] font-extrabold tracking-tight text-[#14213D] leading-[1.1]">
              Group Food Ordering{" "}
              <span className="text-[#FC8019]">Made Smarter.</span>
            </h1>
            <p className="text-lg text-slate-600 leading-relaxed max-w-xl">
              Stop juggling screenshots, mismatched hostel budgets, and messy UPI splits.
              GroupBite AI brings your friends into one live ordering room, optimizes
              combos across veg &amp; non-veg preferences with Python algorithms, and
              splits every rupee fairly.
            </p>
            <div className="flex flex-wrap items-center gap-3.5 pt-2">
              <Link href={user ? "/groups?action=create" : "/register?next=/groups?action=create"}>
                <Button size="lg" className="shadow-card">
                  Create Group Order
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link href={user ? "/groups?action=join" : "/login?next=/groups?action=join"}>
                <Button variant="secondary" size="lg">
                  <QrCode className="h-4 w-4" />
                  Join Group
                </Button>
              </Link>
            </div>
            <div className="pt-4 flex flex-wrap items-center gap-6 text-xs font-medium text-slate-500">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                Real-Time WebSocket Cart
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                Exact Decimal Bill Splitting
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                Sample Campus Restaurants Included
              </span>
            </div>
          </div>

          {/* Visual Showcase Card */}
          <div className="relative">
            <div className="rounded-3xl bg-[#14213D] p-5 sm:p-7 text-white shadow-card">
              <div className="grid grid-cols-2 gap-4">
                <div className="rounded-2xl overflow-hidden h-44 relative">
                  <img
                    src="https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?auto=format&fit=crop&w=700&q=80"
                    alt="Sample Biryani Bowl"
                    className="w-full h-full object-cover"
                  />
                  <span className="absolute bottom-2 left-2 rounded-lg bg-black/70 px-2.5 py-1 text-[11px] font-semibold">
                    Spice Route Biryani
                  </span>
                </div>
                <div className="rounded-2xl overflow-hidden h-44 relative">
                  <img
                    src="https://images.unsplash.com/photo-1513104890138-7c749659a591?auto=format&fit=crop&w=700&q=80"
                    alt="Sample Artisan Pizza"
                    className="w-full h-full object-cover"
                  />
                  <span className="absolute bottom-2 left-2 rounded-lg bg-black/70 px-2.5 py-1 text-[11px] font-semibold">
                    Pizzeria Vesuvio
                  </span>
                </div>
              </div>

              <div className="mt-5 rounded-2xl bg-white/10 p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-orange-300 uppercase tracking-wider">
                    Live AI Budget Optimizer Preview
                  </span>
                  <span className="rounded-full bg-emerald-500/20 text-emerald-300 px-2.5 py-0.5 text-xs font-semibold">
                    ₹142 Saved
                  </span>
                </div>
                <div className="grid grid-cols-3 gap-2 text-center">
                  <div className="rounded-xl bg-white/5 p-2.5">
                    <p className="text-[11px] text-slate-300">Group Budget</p>
                    <p className="text-base font-bold">₹1,000</p>
                  </div>
                  <div className="rounded-xl bg-white/5 p-2.5">
                    <p className="text-[11px] text-slate-300">5 Members</p>
                    <p className="text-base font-bold">2 Veg · 3 NV</p>
                  </div>
                  <div className="rounded-xl bg-[#FC8019] p-2.5">
                    <p className="text-[11px] text-orange-100">Optimized Total</p>
                    <p className="text-base font-bold">₹858.00</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-16 bg-white border-y border-slate-100">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <Badge variant="orange">Simple 4-Step Flow</Badge>
            <h2 className="font-display text-3xl font-bold mt-3">How GroupBite AI Works</h2>
            <p className="text-slate-500 mt-2">
              Designed for hostel wings, study groups, and college clubs ordering together.
            </p>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {[
              {
                step: "01",
                title: "Create & Share Room",
                desc: "Set total budget, individual limits, and delivery point. Share an invite code or QR.",
                icon: QrCode,
              },
              {
                step: "02",
                title: "Add Items Live",
                desc: "Every friend adds their own meals while the shared cart syncs in real time via WebSockets.",
                icon: Users,
              },
              {
                step: "03",
                title: "Optimize with AI",
                desc: "Run our Python optimizer or BiteBot AI to fit dietary tags, allergies, and group budget.",
                icon: Bot,
              },
              {
                step: "04",
                title: "Split & Track",
                desc: "Auto-split delivery, taxes, and discounts to the paisa. Track delivery status live.",
                icon: Calculator,
              },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <Card key={item.step} className="p-6 food-card-hover border-slate-100">
                  <div className="flex items-center justify-between mb-4">
                    <div className="h-11 w-11 rounded-xl bg-orange-50 text-[#FC8019] flex items-center justify-center">
                      <Icon className="h-5 w-5" />
                    </div>
                    <span className="font-display text-2xl font-bold text-slate-200">
                      {item.step}
                    </span>
                  </div>
                  <h3 className="font-bold text-lg text-[#14213D]">{item.title}</h3>
                  <p className="text-sm text-slate-500 mt-1.5 leading-relaxed">{item.desc}</p>
                </Card>
              );
            })}
          </div>
        </div>
      </section>

      {/* Main Feature Cards */}
      <section id="features" className="py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <h2 className="font-display text-3xl font-bold">Built for Real Group Dynamics</h2>
            <p className="text-slate-500 mt-2">
              Every module is backed by persistent database records, strict group access control, and exact decimal arithmetic.
            </p>
          </div>
          <div className="grid md:grid-cols-3 gap-6">
            {[
              {
                title: "Personal + Shared Carts",
                desc: "Each member manages their own cart items and special instructions while watching the live combined group total and remaining budget.",
                icon: Zap,
              },
              {
                title: "Transparent Bill Splitting",
                desc: "Choose Equal or Proportional shared charges. Our paise-exact reconciler guarantees individual shares add up to the exact invoice total.",
                icon: Wallet,
              },
              {
                title: "Role & Group Security",
                desc: "JWT authentication, group invite verification, admin lock/deadline controls, and strict isolation between different groups.",
                icon: ShieldCheck,
              },
            ].map((f) => {
              const Icon = f.icon;
              return (
                <Card key={f.title} className="p-6 food-card-hover">
                  <div className="h-11 w-11 rounded-xl bg-[#14213D] text-white flex items-center justify-center mb-4">
                    <Icon className="h-5 w-5 text-[#FC8019]" />
                  </div>
                  <h3 className="font-bold text-lg">{f.title}</h3>
                  <p className="text-sm text-slate-500 mt-2 leading-relaxed">{f.desc}</p>
                </Card>
              );
            })}
          </div>
        </div>
      </section>

      {/* AI-Powered Ordering Section */}
      <section id="ai-engine" className="py-16 bg-[#14213D] text-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid lg:grid-cols-2 gap-10 items-center">
          <div className="space-y-5">
            <Badge variant="orange">Meet BiteBot AI &amp; Python Optimizer</Badge>
            <h2 className="font-display text-3xl sm:text-4xl font-bold leading-tight">
              Constrained Budget Optimization, Not Hallucinated Math.
            </h2>
            <p className="text-slate-300 leading-relaxed">
              Ask BiteBot in plain English: &ldquo;We are five college students with a ₹1,000 budget.
              Two members are vegetarian. Suggest a group order.&rdquo; BiteBot queries verified
              database menus, runs our Python combinatorial solver across Cheapest, Best Match,
              and Balanced modes, and computes exact ₹ splits.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link href={user ? "/ai-assistant" : "/login?next=/ai-assistant"}>
                <Button size="lg">
                  <Bot className="h-5 w-5" />
                  Try BiteBot AI
                </Button>
              </Link>
              <Link href="/restaurants">
                <Button variant="outline" size="lg" className="bg-transparent text-white border-white/25 hover:bg-white/10">
                  Browse 10 Sample Restaurants
                </Button>
              </Link>
            </div>
          </div>

          <div className="rounded-2xl bg-white/5 border border-white/10 p-6 space-y-4">
            <p className="text-xs font-semibold uppercase tracking-wider text-orange-300">
              Benefits for Students &amp; Hostels
            </p>
            <ul className="space-y-3 text-sm text-slate-200">
              {[
                "Respects strict Vegetarian, Vegan, Eggetarian & allergy constraints per member.",
                "Eliminates awkward post-delivery math with Equal or Proportional GST/delivery splits.",
                "Unlocks group restaurant discounts (10–20% off) that solo orders miss.",
                "Includes QR code invites so roommates join a room in 3 seconds.",
              ].map((line) => (
                <li key={line} className="flex items-start gap-2.5">
                  <CheckCircle2 className="h-5 w-5 text-[#FC8019] shrink-0 mt-0.5" />
                  <span>{line}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-white border-t border-slate-200 py-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
          <div>
            <GroupBiteLogo />
            <p className="text-xs text-slate-500 mt-2 max-w-md">
              Independent prototype &amp; hackathon platform. Sample restaurant listings and
              payment sandbox transactions are simulated for demonstration and are not live Swiggy listings.
            </p>
          </div>
          <div className="flex flex-wrap gap-6 text-sm text-slate-600">
            <Link href="/restaurants" className="hover:text-[#FC8019]">Restaurants</Link>
            <Link href="/groups" className="hover:text-[#FC8019]">Groups</Link>
            <Link href="/ai-assistant" className="hover:text-[#FC8019]">BiteBot AI</Link>
            <Link href="/login" className="hover:text-[#FC8019]">Sign In</Link>
            <a href="mailto:team@groupbite.in" className="hover:text-[#FC8019]">team@groupbite.in</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
