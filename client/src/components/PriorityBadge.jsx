export default function PriorityBadge({ priority }) {
  const styles = {
    Critical: "bg-red-100 text-red-800 border-red-200",
    High: "bg-amber-100 text-amber-800 border-amber-200",
    Medium: "bg-sky-100 text-sky-800 border-sky-200",
    Low: "bg-slate-100 text-slate-700 border-slate-200",
  };
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${
        styles[priority] || styles.Medium
      }`}
    >
      {priority}
    </span>
  );
}
