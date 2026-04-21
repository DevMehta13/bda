"use client";

export interface Toast {
  id: number;
  driverName: string;
  trackingNumber: string;
  from: "green" | "yellow";
  to: "yellow" | "red";
  timestamp: number;
}

const RISK_LABELS: Record<string, { label: string; color: string }> = {
  green: { label: "LOW", color: "text-green-400" },
  yellow: { label: "MEDIUM", color: "text-yellow-400" },
  red: { label: "HIGH", color: "text-red-400" },
};

interface Props {
  toasts: Toast[];
  onDismiss: (id: number) => void;
}

export default function LiveToasts({ toasts, onDismiss }: Props) {
  if (toasts.length === 0) return null;

  return (
    <div className="fixed bottom-4 right-4 z-[9999] flex flex-col gap-2 pointer-events-none">
      {toasts.map((t) => {
        const from = RISK_LABELS[t.from];
        const to = RISK_LABELS[t.to];
        return (
          <div
            key={t.id}
            className="toast-enter pointer-events-auto bg-gray-900 border border-gray-700 rounded-lg px-4 py-3 shadow-lg max-w-xs"
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-sm font-medium text-gray-100">
                  Risk Escalation
                </p>
                <p className="text-xs text-gray-400 mt-1">
                  <span className="text-gray-200 font-medium">{t.driverName}</span>
                  {" "}&middot; {t.trackingNumber}
                </p>
                <p className="text-xs mt-1">
                  <span className={from.color}>{from.label}</span>
                  <span className="text-gray-500"> → </span>
                  <span className={to.color}>{to.label}</span>
                </p>
              </div>
              <button
                onClick={() => onDismiss(t.id)}
                className="text-gray-500 hover:text-gray-300 text-lg leading-none"
              >
                ×
              </button>
            </div>
          </div>
        );
      })}
    </div>
  );
}
