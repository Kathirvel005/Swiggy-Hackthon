import React from "react";
import { UtensilsCrossed } from "lucide-react";

export function GroupBiteLogo({
  dark = false,
  size = "md",
}: {
  dark?: boolean;
  size?: "sm" | "md" | "lg";
}) {
  const iconBox =
    size === "lg" ? "h-11 w-11 rounded-2xl" : size === "sm" ? "h-8 w-8 rounded-xl" : "h-9 w-9 rounded-xl";
  const textSize = size === "lg" ? "text-2xl" : size === "sm" ? "text-base" : "text-xl";

  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <div
        className={`${iconBox} bg-[#FC8019] text-white flex items-center justify-center shadow-sm`}
      >
        <UtensilsCrossed className={size === "lg" ? "h-6 w-6" : "h-5 w-5"} />
      </div>
      <div className="leading-tight">
        <span
          className={`font-display font-bold tracking-tight ${textSize} ${
            dark ? "text-white" : "text-[#14213D] dark:text-white"
          }`}
        >
          GroupBite <span className="text-[#FC8019]">AI</span>
        </span>
      </div>
    </div>
  );
}
