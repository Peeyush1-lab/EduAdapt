import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

const teacherNav = [
  ["/", "Dashboard"], ["/documents", "Documents"], ["/questions", "Questions"], ["/assessments", "Assessments"],
];
const studentNav = [["/", "Dashboard"], ["/assessments", "My Assessments"], ["/learning", "Learning"]];

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const nav = user.role === "teacher" ? teacherNav : studentNav;

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div className="flex items-center gap-6">
            <span className="text-lg font-bold text-brand-600">EduAdapt</span>
            <nav className="flex flex-wrap gap-1">
              {nav.map(([to, label]) => (
                <NavLink key={to} to={to} end={to === "/"}
                  className={({ isActive }) => `rounded-lg px-3 py-1.5 text-sm font-medium ${isActive ? "bg-brand-50 text-brand-700" : "text-slate-600 hover:bg-slate-100"}`}>
                  {label}
                </NavLink>
              ))}
            </nav>
          </div>
          <div className="flex items-center gap-3 text-sm">
            <span className="text-slate-600">{user.full_name} <span className="text-xs capitalize text-slate-400">({user.role})</span></span>
            <button onClick={async () => { await logout(); navigate("/login"); }}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-slate-700 hover:bg-slate-50">Log out</button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6"><Outlet /></main>
    </div>
  );
}
