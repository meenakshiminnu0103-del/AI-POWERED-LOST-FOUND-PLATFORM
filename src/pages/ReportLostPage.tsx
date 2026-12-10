import React, { useState } from "react";
import { Link } from "react-router-dom";
import { AlertCircle, CheckCircle2, ImagePlus, Sparkles, UploadCloud } from "lucide-react";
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

export function ReportLostPage() {
  const [form, setForm] = useState({
    item_name: "",
    category: "Bags",
    description: "",
    lost_date: new Date().toISOString().slice(0, 10),
    approximate_time: "10:30 AM",
    lost_location: "",
    institution_or_event: "Northbridge University Campus",
    colour: "",
    brand: "",
    distinguishing_features: "",
    private_identifying_details: "",
    additional_details: "",
    contact_preference: "in_app",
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

  const handleSubmit = async (e: React.FormEvent, allowDuplicate = false) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const res = await apiRequest<{
        item: { report_code: string };
        ai_workflow: { matches: Array<{ id: string; overall_score: number; reasoning_summary: string }>; duration_ms: number };
      }>("/api/items/lost", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          image_base64: imagePreview,
          image_mime_type: imageMime,
          image_filename: imageName,
          allow_duplicate: allowDuplicate,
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
            <AlertCircle className="h-6 w-6 text-rose-600" /> Report Lost Item
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Submit detailed information. Upon submission, the Central AI Coordinator immediately runs all 6 matching agents.
          </p>
        </div>

        {result ? (
          <Card className="border-emerald-200 bg-emerald-50/40">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-emerald-800">
                <CheckCircle2 className="h-5 w-5" /> Lost Report Submitted ({result.report_code})
              </CardTitle>
              <CardDescription>
                6-Agent LangGraph Coordinator completed matching in {result.duration_ms} ms.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {result.matches.length > 0 ? (
                <div className="space-y-2.5">
                  <div className="text-sm font-bold text-slate-900 flex items-center gap-2">
                    <Sparkles className="h-4 w-4 text-violet-600" />
                    {result.matches.length} Potential AI Match(es) Found!
                  </div>
                  {result.matches.slice(0, 3).map((m) => (
                    <div key={m.id} className="rounded-xl border border-violet-200 bg-white p-3.5 flex flex-wrap items-center justify-between gap-3">
                      <div className="space-y-1 max-w-xl">
                        <ConfidenceBadge score={m.overall_score} />
                        <p className="text-xs text-slate-600">{m.reasoning_summary}</p>
                      </div>
                      <Link to={`/verify/${m.id}`}>
                        <Button size="sm">Verify Ownership</Button>
                      </Link>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-slate-600">
                  No strong found-item matches yet. You will be notified automatically the moment a matching found report arrives.
                </p>
              )}
              <div className="flex gap-3">
                <Link to="/matches">
                  <Button>Open AI Matches</Button>
                </Link>
                <Button variant="outline" onClick={() => setResult(null)}>
                  Submit Another Report
                </Button>
              </div>
            </CardContent>
          </Card>
        ) : (
          <Card>
            <CardContent className="p-6">
              <form onSubmit={(e) => handleSubmit(e, false)} className="space-y-5">
                {error && (
                  <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-700 flex items-center justify-between gap-2">
                    <span>{error}</span>
                    {error.includes("duplicate") && (
                      <Button type="button" size="sm" variant="outline" onClick={(e) => handleSubmit(e, true)}>
                        Submit Anyway
                      </Button>
                    )}
                  </div>
                )}

                <div className="grid sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Item Name *</label>
                    <Input required value={form.item_name} onChange={(e) => setForm({ ...form, item_name: e.target.value })} placeholder="e.g., Black backpack" />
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
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">Item Description *</label>
                  <Textarea
                    required
                    value={form.description}
                    onChange={(e) => setForm({ ...form, description: e.target.value })}
                    placeholder="Describe material, compartments, contents, or condition..."
                  />
                </div>

                <div className="grid sm:grid-cols-3 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Lost Date *</label>
                    <Input type="date" required value={form.lost_date} onChange={(e) => setForm({ ...form, lost_date: e.target.value })} />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Approximate Time</label>
                    <Input value={form.approximate_time} onChange={(e) => setForm({ ...form, approximate_time: e.target.value })} placeholder="10:30 AM" />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Contact Preference</label>
                    <Select value={form.contact_preference} onChange={(e) => setForm({ ...form, contact_preference: e.target.value })}>
                      <option value="in_app">In-App Secure Alerts</option>
                      <option value="email">Email (Protected)</option>
                      <option value="phone">Phone (Protected)</option>
                    </Select>
                  </div>
                </div>

                <div className="grid sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Lost Location *</label>
                    <Input required value={form.lost_location} onChange={(e) => setForm({ ...form, lost_location: e.target.value })} placeholder="e.g., College library, 2nd floor" />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Institution or Event Name *</label>
                    <Input required value={form.institution_or_event} onChange={(e) => setForm({ ...form, institution_or_event: e.target.value })} />
                  </div>
                </div>

                <div className="grid sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Colour</label>
                    <Input value={form.colour} onChange={(e) => setForm({ ...form, colour: e.target.value })} placeholder="e.g., Black, Cobalt Blue" />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">Brand (if applicable)</label>
                    <Input value={form.brand} onChange={(e) => setForm({ ...form, brand: e.target.value })} placeholder="e.g., Wildcraft, Apple, Fossil" />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">Distinguishing Features (Public)</label>
                  <Input value={form.distinguishing_features} onChange={(e) => setForm({ ...form, distinguishing_features: e.target.value })} placeholder="e.g., Small blue keychain attached to side zipper" />
                </div>

                <div className="rounded-xl border border-violet-200 bg-violet-50/50 p-4 space-y-3">
                  <label className="block text-xs font-bold text-violet-900">
                    Private Ownership Proof Details (NEVER shown publicly)
                  </label>
                  <Input
                    value={form.private_identifying_details}
                    onChange={(e) => setForm({ ...form, private_identifying_details: e.target.value })}
                    placeholder="e.g., Silver pen inside front pocket, last 4 digits of ID, lock screen wallpaper..."
                  />
                  <label className="block text-xs font-semibold text-slate-700">Additional Details</label>
                  <Input
                    value={form.additional_details}
                    onChange={(e) => setForm({ ...form, additional_details: e.target.value })}
                    placeholder="Any extra context for campus staff"
                  />
                </div>

                {/* Image Upload */}
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">Upload Item Image (Max 5MB • JPEG, PNG, WEBP)</label>
                  <div className="flex flex-col sm:flex-row items-start sm:items-center gap-4">
                    <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-dashed border-violet-300 bg-violet-50/40 px-4 py-3 text-xs font-semibold text-violet-700 hover:bg-violet-50">
                      <UploadCloud className="h-4 w-4" />
                      <span>{imageName || "Choose image file"}</span>
                      <input type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={handleImageChange} />
                    </label>
                    {imagePreview ? (
                      <img src={imagePreview} alt="Preview" className="h-24 w-32 rounded-xl object-cover border border-slate-200 shadow-xs" />
                    ) : (
                      <div className="flex items-center gap-1.5 text-xs text-slate-400">
                        <ImagePlus className="h-4 w-4" /> Optional reference photo improves visual matching
                      </div>
                    )}
                  </div>
                </div>

                <Button type="submit" size="lg" className="w-full" disabled={submitting}>
                  {submitting ? "Running 6-Agent AI Matching Pipeline..." : "Submit Lost Item & Run AI Matching"}
                </Button>
              </form>
            </CardContent>
          </Card>
        )}
      </div>
    </DashboardLayout>
  );
}
