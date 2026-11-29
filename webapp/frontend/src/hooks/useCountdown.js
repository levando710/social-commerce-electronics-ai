import { useEffect, useState } from 'react';

const secondsTo = (deadline) => Math.max(0, Math.ceil((deadline - Date.now()) / 1000));

/** Seconds left until `deadline` (epoch ms), ticking once a second; 0 without a deadline. */
export function useCountdown(deadline) {
  const [, setTick] = useState(0);
  useEffect(() => {
    if (!deadline || deadline <= Date.now()) return undefined;
    const timer = setInterval(() => {
      setTick((n) => n + 1);
      if (Date.now() >= deadline) clearInterval(timer);
    }, 1000);
    return () => clearInterval(timer);
  }, [deadline]);
  return deadline ? secondsTo(deadline) : 0;
}

/** 272 → "04:32". */
export const clock = (seconds) => [Math.floor(seconds / 60), seconds % 60].map((n) => String(n).padStart(2, '0')).join(':');
