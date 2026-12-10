import React, { useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, Lock, PackageCheck, Sparkles, UploadCloud } from "lucide-react";
import { apiRequest } from "@/services/api";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select, Textarea } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { ConfidenceBadge } from "@/components/ConfidenceBadge";

const CATEGORIES = [
  "Identification cards",
  "Mobile phones",
  "Laptops",
  "Wallets",
  "Bags",
  "Books",
  "Watches",
  "Jewellery",
  "Electronic devices",
  "Clothing",
  "Personal accessories",
  "Other",
];

export function ReportFoundPage() {
  const [form, setForm] = useState({
    item_name: "",
    category: "Bags",
    description: "",
    found_date: new Date().toISOString().slice(0, 10),
    approximate_time: "11:20 AM",
    found_location: "",
    institution_or_event: "Northbridge University Campus",
    colour: "",
    brand: "",
    distinguishing_features: "",
    private_identifying_details: "",
    current_item_status: "submitted_to_desk",
    handover_location: "Student Union Ground Floor Security Desk",
  });
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [imageMime, setImageMime] = useState<string | undefined>();
  const [imageName, setImageName] = useState<string | undefined>();
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<{
    report_code: string;
    matches: Array<{ id: string; overall_score: number; reasoning_summary: string }>;
    duration_ms: number;
  } | null>(null);

  const handleImageChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
      setError("Image size exceeds 5 MB limit.");
      return;
    }
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
      setError("Please upload a JPEG, PNG, or WEBP image.");
      return;
    }
    setError("");
    setImageMime(file.type);
    setImageName(file.name);
    const reader = new FileReader();
    reader.onload = () => setImagePreview(reader.result as string);
    reader.readAsDataURL(file);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const res = await apiRequest<{
        item: { report_code: string };
        ai_workflow: { matches: Array<{ id: string; overall_score: number; reasoning_summary: string }>; duration_ms: number };
      }>("/api/items/found", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          image_base64: imagePreview,
          image_mime_type: imageMime,
          image_filename: imageName,
        }),
      });
      setResult({
        report_code: res.item.report_code,
        matches: res.ai_workflow.matches,
        duration_ms: res.ai_workflow.duration_ms,
      });
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="max-w-4xl mx-auto space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900 flex items-center gap-2">
            <PackageCheck className="h-6 w-6 text-emerald-600" /> Report Found Item
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Help reunite a found item with its owner. Sensitive ID numbers and hidden identifying marks are protected automatically.
          </p>
        </div>

        <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900 flex items-start gap-2.5">
          <Lock className="h-4 w-4 text-amber-700 shrink-0 mt-0.5" />
          <span>
            <strong>Privacy Guard:</strong> Do not put complete ID numbers or private contact info in the public description. Put hidden proof details in the encrypted verification field below so only the Ownership Agent can ask claimants about them.
          </span>
        </div>

        {result ? (
          <Card className="border-emerald-200 bg-emerald-50/40">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-emerald-800">
                <CheckCircle2 className="h-5 w-5" /> Found Item Logged ({result.report_code})
              </CardTitle>
              <CardDescription>
                AI Coordinator evaluated lost reports in {result.duration_ms} ms and notified potential owners.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {result.matches.length > 0 && (
                <div className="space-y-2">
                  <div className="text-sm font-bold text-slate-900 flex items-center gap-2">
                    <Sparkles className="h-4 w-4 text-violet-600" />
                    {result.matches.length} Potential Owner Match(es) Identified
                  </div>
                  {result.matches.slice(0, 3).map((m) => (
                    <div key={m.id} className="rounded-xl border border-violet-200 bg-white p-3">
                      <ConfidenceBadge score={m.overall_score} />
                      <p className="mt-1 text-xs text-slate-600">{m.reasoning_summary}</p>
                    </div>
                  ))}
                </div>
              )}
              <div className="flex gap-3">
                <Link to="/browse">
                  <Button>Browse Items</Button>
                </Link>
                <Button variant="outline" onClick={() => setResult(null)}>
                  Report Another Found Item
                </Button>
              </div>
            </CardContent>
          </Card>
        ) : (
          <Card>
            <CardContent className="p-6">
              <form onSubmit={handleSubmit} className="space-y-5">
                {error && (
                  <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-700">
                    {error}
                  </div>
                )}

                <div className="grid sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Item Name *</label>
                    <Input required value={form.item_name} onChange={(e) => setForm({ ...form, item_name: e.target.value })} placeholder="e.g., Black school bag" />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Category *</label>
                    <Select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
                      {CATEGORIES.map((c) => (
                        <option key={c} value={c}>{c}</option>
                      ))}
                    </Select>
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">Public Description *</label>
                  <Textarea
                    required
                    value={form.description}
                    onChange={(e) => setForm({ ...form, description: e.target.value })}
                    placeholder="General visible appearance without exposing full serial or ID numbers..."
                  />
                </div>

                <div className="grid sm:grid-cols-3 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Found Date *</label>
                    <Input type="date" required value={form.found_date} onChange={(e) => setForm({ ...form, found_date: e.target.value })} />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Approximate Time</label>
                    <Input value={form.approximate_time} onChange={(e) => setForm({ ...form, approximate_time: e.target.value })} />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Current Item Status</label>
                    <Select value={form.current_item_status} onChange={(e) => setForm({ ...form, current_item_status: e.target.value })}>
                      <option value="held_by_finder">Held by Finder</option>
                      <option value="submitted_to_desk">Submitted to Help Desk</option>
                      <option value="in_security_custody">In Security Custody</option>
                    </Select>
                  </div>
                </div>

                <div className="grid sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Found Location *</label>
                    <Input required value={form.found_location} onChange={(e) => setForm({ ...form, found_location: e.target.value })} placeholder="e.g., Near college library" />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Institution or Event *</label>
                    <Input required value={form.institution_or_event} onChange={(e) => setForm({ ...form, institution_or_event: e.target.value })} />
                  </div>
                </div>

                <div className="grid sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Colour</label>
                    <Input value={form.colour} onChange={(e) => setForm({ ...form, colour: e.target.value })} placeholder="e.g., Black" />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Brand (if visible)</label>
                    <Input value={form.brand} onChange={(e) => setForm({ ...form, brand: e.target.value })} placeholder="e.g., Wildcraft" />
                  </div>
                </div>

                <div className="grid sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Visible Distinguishing Features</label>
                    <Input value={form.distinguishing_features} onChange={(e) => setForm({ ...form, distinguishing_features: e.target.value })} placeholder="e.g., Blue keychain attached" />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Handover / Collection Desk Location</label>
                    <Input value={form.handover_location} onChange={(e) => setForm({ ...form, handover_location: e.target.value })} />
                  </div>
                </div>

                <div className="rounded-xl border border-violet-200 bg-violet-50/60 p-4">
                  <label className="block text-xs font-bold text-violet-900 mb-1.5">
                    Protected Verification Detail (Used ONLY by Ownership Verification Agent, NEVER public)
                  </label>
                  <Input
                    value={form.private_identifying_details}
                    onChange={(e) => setForm({ ...form, private_identifying_details: e.target.value })}
                    placeholder="e.g., Silver pen in outer pocket, specific sticker inside, last 4 digits..."
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">Upload Found Item Photo (Max 5MB)</label>
                  <div className="flex items-center gap-4">
                    <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-dashed border-emerald-300 bg-emerald-50/40 px-4 py-3 text-xs font-semibold text-emerald-800 hover:bg-emerald-50">
                      <UploadCloud className="h-4 w-4" />
                      <span>{imageName || "Upload photo"}</span>
                      <input type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={handleImageChange} />
                    </label>
                    {imagePreview && (
                      <img src={imagePreview} alt="Preview" className="h-24 w-32 rounded-xl object-cover border border-slate-200" />
                    )}
                  </div>
                </div>

                <Button type="submit" size="lg" variant="navy" className="w-full" disabled={submitting}>
                  {submitting ? "Running AI Matching..." : "Submit Found Item Report"}
                </Button>
              </form>
            </CardContent>
          </Card>
        )}
      </div>
    </DashboardLayout>
  );
}
