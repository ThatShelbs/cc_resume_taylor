import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, FileText, LineChart, Search, Sparkles } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { ThreadRule } from "@/components/shared/brand";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { api } from "@/lib/api/client";
import { ROUTES } from "@/lib/routes";
import { StepHeader } from "./StepHeader";

export function WelcomeStep({ onNext }: { onNext: () => void }) {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const sample = useMutation({
    mutationFn: () => api.post("/api/demo/load"),
    onSuccess: async () => {
      await qc.invalidateQueries();
      toast.success("Sample data loaded. Clear it from the banner when you're ready for your own.");
      navigate(ROUTES.projects);
    },
    onError: (e: Error) => toast.error(e.message),
  });
  const points = [
    { icon: Search, title: "Find roles worth applying to", text: "Agentic searches across company career pages and job boards, scored against your real experience with quoted evidence." },
    { icon: FileText, title: "Tailor truthfully", text: "Every bullet comes from your own resume and profile, numbers are checked, and an optional Experience Check-In fills real gaps." },
    { icon: LineChart, title: "Track every outcome", text: "Follow each posting from prospect to offer and see which resumes earn interviews. Your data stays on this computer." },
  ];
  return (
    <div>
      <ThreadRule className="mb-5" />
      <StepHeader eyebrow="Welcome to Job Taylor" title="Find the role. Tailor your story.">
        Job Taylor searches the web for roles worth your time, tailors your real experience to each one, and tracks every application
        to an outcome. Setup takes about two minutes: upload the resume you already have and confirm your profile.
      </StepHeader>
      <div className="grid gap-3 sm:grid-cols-3">
        {points.map(({ icon: Icon, title, text }) => (
          <Card key={title} className="p-5">
            <div className="flex size-9 items-center justify-center rounded-xl bg-primary/10">
              <Icon className="size-4 text-primary" />
            </div>
            <div className="mt-4 text-sm font-semibold">{title}</div>
            <p className="mt-1 text-[13px] leading-relaxed text-muted-foreground">{text}</p>
          </Card>
        ))}
      </div>
      <div className="mt-8 flex flex-wrap items-center gap-3">
        <Button variant="gradient" size="lg" onClick={onNext}>
          Get started <ArrowRight />
        </Button>
        <Button variant="outline" size="lg" disabled={sample.isPending} onClick={() => sample.mutate()}>
          <Sparkles /> {sample.isPending ? "Loading sample..." : "Try it with sample data"}
        </Button>
      </div>
      <p className="mt-3 max-w-xl text-xs text-muted-foreground">
        The sample is a made-up applicant (Jordan Rivera) with a profile, resume, and three example jobs, so you can look around
        without entering anything about yourself. You can remove it at any time.
      </p>
    </div>
  );
}
