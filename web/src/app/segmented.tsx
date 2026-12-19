"use client";
import { motion } from "framer-motion";
import { useId } from "react";

/* iOS-style segmented control. The selected pill slides between options on a
   critically damped spring (apple-design: spatial continuity, no overshoot). */
export default function Segmented<T extends string | number>({
  options,
  value,
  onChange,
  label,
  format = (v) => String(v),
  small = false,
}: {
  options: readonly T[];
  value: T;
  onChange: (v: T) => void;
  label: string;
  format?: (v: T) => string;
  small?: boolean;
}) {
  const id = useId();
  return (
    <div
      className={"segmented" + (small ? " small" : "")}
      role="radiogroup"
      aria-label={label}
    >
      {options.map((o) => {
        const on = o === value;
        return (
          <button
            key={String(o)}
            type="button"
            role="radio"
            aria-checked={on}
            className={on ? "on" : ""}
            onClick={() => onChange(o)}
          >
            {on && (
              <motion.span
                layoutId={id}
                className="thumb"
                transition={{ type: "spring", bounce: 0, duration: 0.32 }}
              />
            )}
            <span className="text">{format(o)}</span>
          </button>
        );
      })}
    </div>
  );
}
