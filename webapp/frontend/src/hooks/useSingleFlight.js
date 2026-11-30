import { useRef } from 'react';

/** Returns run(fn): ignored while an earlier call of this component is still running (double click, Enter twice). */
export function useSingleFlight() {
  const running = useRef(false);
  return async (fn) => {
    if (running.current) return undefined;
    running.current = true;
    try {
      return await fn();
    } finally {
      running.current = false;
    }
  };
}
