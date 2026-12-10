import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Compass, KeyRound, ShieldCheck, Sparkles, UserPlus } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { apiRequest } from "@/services/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

interface DemoAccount {
  role: string;
  label: string;
  email: string;
}

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("student@northbridge.edu");
  const [password, setPassword] = useState("Demo@1234");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [demoAccounts, setDemoAccounts] = useState<DemoAccount[]>([]);

  useEffect(() => {
    apiRequest<{ accounts: DemoAccount[] }>("/api/auth/demo-accounts")
      .then((res) => setDemoAccounts(res.accounts))
      .catch(() => {});
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(email, password);
      navigate("/dashboard");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSubmitting(false);
    }
  };

  const quickLogin = async (demoEmail: string) => {
    setEmail(demoEmail);
    setPassword("Demo@1234");
    setError("");
    setSubmitting(true);
    try {
      await login(demoEmail, "Demo@1234");
      navigate("/dashboard");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-indigo-950 to-violet-950 flex items-center justify-center p-4">
      <div className="w-full max-w-4xl grid md:grid-cols-2 gap-6 items-stretch">
        <Card className="bg-white border-0 shadow-2xl">
          <CardHeader className="pb-2">
            <Link to="/" className="inline-flex items-center gap-2 text-violet-700 font-extrabold text-lg mb-2">
              <Compass className="h-5 w-5" /> FindIt
            </Link>
            <CardTitle className="text-2xl">Welcome back</CardTitle>
            <CardDescription>Sign in to report lost/found items, view AI matches, and verify ownership.</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4 mt-2">
              {error && (
                <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-700">
                  {error}
                </div>
              )}
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Email Address</label>
                <Input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@northbridge.edu" />
              </div>
              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label className="block text-xs font-semibold text-slate-700">Password</label>
                  <Link to="/forgot-password" className="text-xs font-medium text-violet-600 hover:underline">
                    Forgot password?
                  </Link>
                </div>
                <Input type="password" required value={password} onChange={(e) => setPassword(e.target.value)} />
              </div>
              <Button type="submit" className="w-full" disabled={submitting}>
                {submitting ? "Signing in..." : "Sign In"}
              </Button>
            </form>
            <p className="mt-5 text-center text-xs text-slate-500">
              New to FindIt?{" "}
              <Link to="/register" className="font-semibold text-violet-700 hover:underline">
                Create an account
              </Link>
            </p>
          </CardContent>
        </Card>

        {/* Campus Demo Quick-Login Panel */}
        <div className="rounded-2xl border border-white/15 bg-white/10 p-6 text-white backdrop-blur-md flex flex-col justify-between">
          <div>
            <div className="inline-flex items-center gap-1.5 rounded-full bg-violet-500/30 border border-violet-400/30 px-3 py-1 text-xs font-semibold text-violet-200 mb-4">
              <Sparkles className="h-3.5 w-3.5" />
              Northbridge University Demo Mode
            </div>
            <h3 className="text-xl font-bold">1-Click Role Switcher</h3>
            <p className="mt-1.5 text-xs text-slate-300 leading-relaxed">
              Test every role in the college campus scenario immediately (Password: <code className="bg-white/15 px-1.5 py-0.5 rounded">Demo@1234</code>).
            </p>
            <div className="mt-5 space-y-2.5">
              {demoAccounts.map((acc) => (
                <button
                  key={acc.email}
                  type="button"
                  disabled={submitting}
                  onClick={() => quickLogin(acc.email)}
                  className="w-full text-left rounded-xl border border-white/15 bg-slate-950/50 hover:bg-violet-600/40 px-4 py-3 transition-all cursor-pointer flex items-center justify-between"
                >
                  <div>
                    <div className="text-sm font-semibold text-white">{acc.label}</div>
                    <div className="text-xs text-slate-300">{acc.email}</div>
                  </div>
                  <span className="rounded-lg bg-white/10 px-2.5 py-1 text-[11px] font-bold uppercase text-violet-200">
                    {acc.role}
                  </span>
                </button>
              ))}
            </div>
          </div>
          <div className="mt-6 flex items-center gap-2 text-[11px] text-slate-300 border-t border-white/10 pt-4">
            <ShieldCheck className="h-4 w-4 text-emerald-400 shrink-0" />
            Role-based access control &amp; private verification data protection active.
          </div>
        </div>
      </div>
    </div>
  );
}

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    phone: "",
    department: "",
    student_or_staff_id: "",
  });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await register(form);
      navigate("/dashboard");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-indigo-950 to-violet-950 flex items-center justify-center p-4">
      <Card className="w-full max-w-lg border-0 shadow-2xl">
        <CardHeader>
          <div className="flex items-center gap-2 text-violet-700 font-bold text-sm mb-1">
            <UserPlus className="h-4 w-4" /> FindIt Registration
          </div>
          <CardTitle className="text-2xl">Create your FindIt account</CardTitle>
          <CardDescription>Your ID number and contact info are masked &amp; never displayed publicly.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-3.5">
            {error && (
              <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-700">
                {error}
              </div>
            )}
            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name *</label>
                <Input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} placeholder="Ananya Verma" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Email *</label>
                <Input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="ananya@northbridge.edu" />
              </div>
            </div>
            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Password (min 6 chars) *</label>
                <Input type="password" required minLength={6} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Phone (Private)</label>
                <Input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} placeholder="+91-98xxx-xxxxx" />
              </div>
            </div>
            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Department / Unit</label>
                <Input value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} placeholder="Computer Science" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Student / Staff ID (Masked)</label>
                <Input value={form.student_or_staff_id} onChange={(e) => setForm({ ...form, student_or_staff_id: e.target.value })} placeholder="NBU-2026-4410" />
              </div>
            </div>
            <Button type="submit" className="w-full mt-2" disabled={submitting}>
              {submitting ? "Creating account..." : "Create Account"}
            </Button>
          </form>
          <p className="mt-4 text-center text-xs text-slate-500">
            Already registered?{" "}
            <Link to="/login" className="font-semibold text-violet-700 hover:underline">
              Sign in here
            </Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiRequest<{ message: string }>("/api/auth/recover-password", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
    setMessage(res.message);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-indigo-950 to-violet-950 flex items-center justify-center p-4">
      <Card className="w-full max-w-md border-0 shadow-2xl">
        <CardHeader>
          <div className="flex items-center gap-2 text-violet-700 font-bold text-sm mb-1">
            <KeyRound className="h-4 w-4" /> Password Recovery
          </div>
          <CardTitle>Reset your password</CardTitle>
          <CardDescription>Enter your institutional email to receive recovery instructions.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            {message && (
              <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-800">{message}</div>
            )}
            <Input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@northbridge.edu" />
            <Button type="submit" className="w-full">Send Reset Instructions</Button>
          </form>
          <p className="mt-4 text-center text-xs">
            <Link to="/login" className="font-semibold text-violet-700 hover:underline">
              Back to Sign In
            </Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
