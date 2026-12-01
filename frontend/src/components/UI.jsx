import { Link } from "react-router-dom";

export const Card = ({ title, action, children, className = "" }) => (
  <section className={`rounded-xl border border-slate-200 bg-white p-5 shadow-sm ${className}`}>
    {(title || action) && (
      <div className="mb-4 flex items-center justify-between">
        {title && <h2 className="text-base font-semibold text-slate-900">{title}</h2>}
        {action}
      </div>
    )}
    {children}
  </section>
);

const variants = {
  primary: "bg-brand-500 text-white hover:bg-brand-600 disabled:opacity-50",
  secondary: "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 disabled:opacity-50",
  danger: "bg-red-600 text-white hover:bg-red-700 disabled:opacity-50",
  success: "bg-emerald-600 text-white hover:bg-emerald-700 disabled:opacity-50",
};

export const Button = ({ variant = "primary", className = "", ...props }) => (
  <button
    className={`inline-flex items-center justify-center rounded-lg px-4 py-2 text-sm font-medium transition ${variants[variant]} ${className}`}
    {...props}
  />
);

export const LinkButton = ({ to, children, variant = "primary" }) => (
  <Link to={to} className={`inline-flex items-center rounded-lg px-4 py-2 text-sm font-medium transition ${variants[variant]}`}>
    {children}
  </Link>
);

const badgeColors = {
  green: "bg-emerald-100 text-emerald-700", red: "bg-red-100 text-red-700", amber: "bg-amber-100 text-amber-800",
  blue: "bg-blue-100 text-blue-700", slate: "bg-slate-100 text-slate-700",
};
export const Badge = ({ color = "slate", children }) => (
  <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${badgeColors[color]}`}>{children}</span>
);

export const statusColor = (s) =>
  ({ approved: "green", processed: "green", completed: "green", rejected: "red", failed: "red",
     pending: "amber", processing: "amber", assigned: "blue", easy: "green", medium: "amber", hard: "red",
     strong: "green", weak: "red", moderate: "amber" }[s] || "slate");

export const Stat = ({ label, value, hint }) => (
  <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
    <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
    <p className="mt-1 text-2xl font-semibold text-slate-900">{value}</p>
    {hint && <p className="mt-0.5 text-xs text-slate-500">{hint}</p>}
  </div>
);

export const Spinner = () => (
  <div className="flex justify-center py-10"><div className="h-7 w-7 animate-spin rounded-full border-2 border-brand-500 border-t-transparent" /></div>
);

export const Alert = ({ type = "error", children }) =>
  children ? (
    <div className={`rounded-lg border px-4 py-3 text-sm ${type === "error" ? "border-red-200 bg-red-50 text-red-700" : "border-emerald-200 bg-emerald-50 text-emerald-700"}`}>
      {children}
    </div>
  ) : null;

export const Empty = ({ children }) => <p className="py-8 text-center text-sm text-slate-500">{children}</p>;

export const Field = ({ label, children }) => (
  <div><label>{label}</label>{children}</div>
);
