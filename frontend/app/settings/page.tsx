"use client";

import { useEffect, useState } from "react";
import { Shield, UserPlus } from "lucide-react";
import { CargoMindAPI, setStoredSession } from "@/services/api";
import type { UserSummary } from "@/types";

interface RoleInfo {
  role: string;
  description: string;
  permissions: string[];
}

const UI_FEATURE_MATRIX = [
  { feature: "Operations Dashboard & Charts", ADMIN: "✅", MANAGER: "✅", ANALYST: "✅", AUDITOR: "✅" },
  { feature: "Search Shipments & Timelines", ADMIN: "✅", MANAGER: "✅", ANALYST: "✅", AUDITOR: "✅" },
  { feature: "AI Logistics Assistant (SSE + History)", ADMIN: "✅", MANAGER: "✅", ANALYST: "✅", AUDITOR: "✅" },
  { feature: "Create / Update Operational Tasks", ADMIN: "✅", MANAGER: "✅", ANALYST: "✅", AUDITOR: "❌ (Read-only)" },
  { feature: "Create Notification Drafts (PENDING_APPROVAL)", ADMIN: "✅", MANAGER: "✅", ANALYST: "✅", AUDITOR: "❌" },
  { feature: "Approve / Reject Notification Drafts (HITL)", ADMIN: "✅", MANAGER: "✅", ANALYST: "❌ (403)", AUDITOR: "❌ (403)" },
  { feature: "View Audit Logs & Evaluation Results", ADMIN: "✅", MANAGER: "✅", ANALYST: "❌ (403)", AUDITOR: "✅" },
  { feature: "Trigger RAG Ingestion & Evaluations", ADMIN: "✅", MANAGER: "❌ (403)", ANALYST: "❌ (403)", AUDITOR: "❌ (403)" },
  { feature: "Create / Manage Users & Roles", ADMIN: "✅", MANAGER: "❌ (403)", ANALYST: "❌ (403)", AUDITOR: "❌ (403)" },
];

export default function SettingsPage() {
  const [currentUser, setCurrentUser] = useState<UserSummary | null>(null);
  const [permissions, setPermissions] = useState<string[]>([]);
  const [roleDesc, setRoleDesc] = useState("");
  const [roles, setRoles] = useState<RoleInfo[]>([]);
  const [users, setUsers] = useState<UserSummary[]>([]);

  // Login form state
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");

  // Admin create-user form state
  const [newUsername, setNewUsername] = useState("");
  const [newEmail, setNewEmail] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [newRole, setNewRole] = useState("ANALYST");

  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadSession = async () => {
    try {
      const me = await CargoMindAPI.me();
      setCurrentUser(me.user);
      setPermissions(me.permissions || []);
      setRoleDesc(me.role_description || "");
      if (me.user.role === "ADMIN") {
        const uList = await CargoMindAPI.listUsers();
        setUsers(uList || []);
      } else {
        setUsers([]);
      }
    } catch {
      setCurrentUser(null);
      setPermissions([]);
      setUsers([]);
    }
  };

  useEffect(() => {
    CargoMindAPI.roles().then((r) => setRoles(r.roles || [])).catch(() => {});
    loadSession();
  }, []);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      const res = await CargoMindAPI.login(username.trim(), password);
      setStoredSession(res.access_token, res.user, res.permissions || []);
      setPassword("");
      setMessage(`Signed in as ${res.user.username} (${res.user.role}).`);
      await loadSession();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleSignOut = () => {
    setStoredSession(null, null, []);
    setCurrentUser(null);
    setPermissions([]);
    setUsers([]);
    setMessage("Signed out.");
  };

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      const created = await CargoMindAPI.createUser({
        username: newUsername.trim(),
        email: newEmail.trim(),
        password: newPassword,
        role: newRole,
      });
      setMessage(`Created user '${created.username}' with role ${created.role}.`);
      setNewUsername("");
      setNewEmail("");
      setNewPassword("");
      setNewRole("ANALYST");
      const uList = await CargoMindAPI.listUsers();
      setUsers(uList || []);
    } catch (err: any) {
      setError(err.message);
    }
  };

  const toggleUserActive = async (u: UserSummary) => {
    setError(null);
    try {
      await CargoMindAPI.updateUser(u.user_id, { is_active: !u.is_active });
      const uList = await CargoMindAPI.listUsers();
      setUsers(uList || []);
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Authentication & Role Management</h1>
        <p className="text-sm text-slate-500">
          Secure bcrypt password authentication with strict backend-enforced RBAC. Only <strong>ADMIN</strong> users can create or manage accounts.
        </p>
      </div>

      {message && <div className="text-sm text-emerald-800 bg-emerald-50 border border-emerald-200 px-4 py-2.5 rounded-lg">{message}</div>}
      {error && <div className="text-sm text-red-700 bg-red-50 border border-red-200 px-4 py-2.5 rounded-lg">{error}</div>}

      {/* Sign In or Current Profile */}
      {!currentUser ? (
        <form onSubmit={handleLogin} className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm max-w-md space-y-4">
          <div className="flex items-center gap-2 text-slate-900 font-semibold">
            <Shield className="w-5 h-5 text-blue-600" />
            <span>Sign In to CargoMind</span>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Username</label>
            <input
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="admin"
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Password</label>
            <input
              required
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <button
            type="submit"
            className="w-full py-2.5 text-sm font-semibold bg-blue-600 text-white rounded-lg hover:bg-blue-700"
          >
            Sign In
          </button>
        </form>
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-xs text-slate-500">Signed in as</div>
              <div className="text-lg font-semibold text-slate-900">
                {currentUser.username}{" "}
                <span className="ml-1 text-xs font-bold px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-200">
                  {currentUser.role}
                </span>
              </div>
              <div className="text-xs text-slate-500 mt-1">{roleDesc}</div>
            </div>
            <button onClick={handleSignOut} className="px-3 py-1.5 text-xs border border-slate-300 rounded-lg hover:bg-slate-50">
              Sign out
            </button>
          </div>
          <div>
            <div className="text-[11px] font-semibold uppercase text-slate-400 mb-1.5">Your Active Permissions</div>
            <div className="flex flex-wrap gap-1.5">
              {permissions.map((p) => (
                <span key={p} className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200">
                  {p}
                </span>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* ADMIN-only User Management */}
      {currentUser?.role === "ADMIN" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <form onSubmit={handleCreateUser} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
              <UserPlus className="w-4 h-4 text-blue-600" />
              <span>Create New User (ADMIN)</span>
            </div>
            <input
              required
              value={newUsername}
              onChange={(e) => setNewUsername(e.target.value)}
              placeholder="Username (min 3 chars)"
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
            <input
              required
              type="email"
              value={newEmail}
              onChange={(e) => setNewEmail(e.target.value)}
              placeholder="Email address"
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
            <input
              required
              type="password"
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              placeholder="Password (min 8 chars)"
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
            <select
              value={newRole}
              onChange={(e) => setNewRole(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
            >
              <option value="ANALYST">ANALYST</option>
              <option value="MANAGER">MANAGER</option>
              <option value="AUDITOR">AUDITOR</option>
              <option value="ADMIN">ADMIN</option>
            </select>
            <button type="submit" className="w-full py-2 text-sm font-medium bg-slate-900 text-white rounded-lg hover:bg-slate-800">
              Create Account
            </button>
          </form>

          <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
            <div className="px-4 py-3 border-b border-slate-200 text-sm font-semibold">
              Authenticated Accounts ({users.length})
            </div>
            <div className="divide-y divide-slate-100 max-h-80 overflow-y-auto">
              {users.map((u) => (
                <div key={u.user_id} className="px-4 py-3 flex items-center justify-between text-xs">
                  <div>
                    <div className="font-semibold text-slate-900">
                      {u.username} <span className="text-slate-400 font-normal">({u.role})</span>
                    </div>
                    <div className="text-slate-500">{u.email}</div>
                  </div>
                  <button
                    disabled={u.user_id === currentUser.user_id}
                    onClick={() => toggleUserActive(u)}
                    className={`px-2.5 py-1 rounded border text-[11px] font-medium disabled:opacity-40 ${
                      u.is_active
                        ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                        : "border-red-200 bg-red-50 text-red-700"
                    }`}
                  >
                    {u.is_active ? "Active" : "Disabled"}
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Role Permissions Classification Matrix */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-200 text-sm font-semibold text-slate-900">
          Role-Based Access Control (RBAC) Matrix
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead className="bg-slate-50 uppercase text-slate-500">
              <tr>
                <th className="px-4 py-2.5 text-left">Capability / UI Feature</th>
                <th className="px-4 py-2.5 text-center">ADMIN</th>
                <th className="px-4 py-2.5 text-center">MANAGER</th>
                <th className="px-4 py-2.5 text-center">ANALYST</th>
                <th className="px-4 py-2.5 text-center">AUDITOR</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {UI_FEATURE_MATRIX.map((row) => (
                <tr key={row.feature} className="hover:bg-slate-50">
                  <td className="px-4 py-2.5 font-medium text-slate-800">{row.feature}</td>
                  <td className="px-4 py-2.5 text-center">{row.ADMIN}</td>
                  <td className="px-4 py-2.5 text-center">{row.MANAGER}</td>
                  <td className="px-4 py-2.5 text-center">{row.ANALYST}</td>
                  <td className="px-4 py-2.5 text-center">{row.AUDITOR}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {roles.length > 0 && (
          <div className="px-4 py-3 bg-slate-50 border-t border-slate-200 grid grid-cols-1 md:grid-cols-2 gap-2 text-[11px] text-slate-600">
            {roles.map((r) => (
              <div key={r.role}>
                <strong className="text-slate-800">{r.role}:</strong> {r.description}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
