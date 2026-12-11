import React, { createContext, useCallback, useContext, useState } from 'react';

const ToastContext = createContext(null);

export function ToastProvider({ children }) {
  const [toast, setToast] = useState('');

  const notify = useCallback((msg) => {
    setToast(msg);
    window.clearTimeout(window.__dgToast);
    window.__dgToast = window.setTimeout(() => setToast(''), 2600);
  }, []);

  return (
    <ToastContext.Provider value={{ toast, notify }}>
      {children}
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error('useToast must be used within ToastProvider');
  return ctx;
}
