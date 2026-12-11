import { LoaderCircle } from "lucide-react";

export default function LoadingScreen({ label = "Loading…" }) {
  return (
    <div className="flex min-h-[45vh] flex-col items-center justify-center gap-3 text-slate-400">
      <LoaderCircle className="h-7 w-7 animate-spin text-ember-400" aria-hidden="true" />
      <p className="text-sm font-medium" role="status">
        {label}
      </p>
    </div>
  );
}
