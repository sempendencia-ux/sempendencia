// src/hooks/useToast.js
import { useState, useCallback } from "react";
let _id = 0;
export function useToast() {
  const [toasts, setToasts] = useState([]);
  const toast = useCallback(({ title, description, type = "info", duration = 4000 }) => {
    const id = ++_id;
    setToasts(p => [...p, { id, title, description, type }]);
    setTimeout(() => setToasts(p => p.filter(t => t.id !== id)), duration);
  }, []);
  const success = (t, d) => toast({ title: t, description: d, type: "success" });
  const error   = (t, d) => toast({ title: t, description: d, type: "error" });
  const warn    = (t, d) => toast({ title: t, description: d, type: "warning" });
  const dismiss = (id)   => setToasts(p => p.filter(t => t.id !== id));
  return { toasts, toast, success, error, warn, dismiss };
}
