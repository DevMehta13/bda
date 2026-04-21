"use client";

export default function MapLegend() {
  return (
    <div className="absolute bottom-6 left-3 z-[1000] bg-gray-900/90 border border-gray-700 rounded-lg px-3 py-2.5 text-xs space-y-1.5 pointer-events-auto">
      <p className="font-semibold text-gray-300 text-[11px] uppercase tracking-wider mb-1">Legend</p>
      <div className="flex items-center gap-2">
        <span className="w-3 h-3 rounded-full bg-green-500 border border-white/40 inline-block" />
        <span className="text-gray-400">On Track</span>
      </div>
      <div className="flex items-center gap-2">
        <span className="w-3 h-3 rounded-full bg-yellow-500 border border-white/40 inline-block" />
        <span className="text-gray-400">At Risk (SLA &lt; 20m)</span>
      </div>
      <div className="flex items-center gap-2">
        <span className="w-3 h-3 rounded-full bg-red-500 border border-white/40 inline-block" />
        <span className="text-gray-400">Critical (SLA &lt; 10m)</span>
      </div>
      <hr className="border-gray-700" />
      <div className="flex items-center gap-2">
        <span className="w-3 h-3 rounded-full bg-green-500/50 border border-white/20 inline-block" />
        <span className="text-gray-500">Idle (no order)</span>
      </div>
      <div className="flex items-center gap-2">
        <span className="w-2.5 h-2.5 rounded-full border-2 border-dashed border-red-400 inline-block" />
        <span className="text-gray-500">Delivery destination</span>
      </div>
    </div>
  );
}
