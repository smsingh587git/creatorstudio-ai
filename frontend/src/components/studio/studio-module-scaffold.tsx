import { ShieldCheck, Terminal, Workflow } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

interface StudioModuleScaffoldProps {
  title: string;
  subtitle: string;
  apiEndpoint: string;
  capabilities: string[];
}

export function StudioModuleScaffold({
  title,
  subtitle,
  apiEndpoint,
  capabilities,
}: StudioModuleScaffoldProps) {
  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
            <Badge variant="secondary">Phase 0 Foundation</Badge>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">{subtitle}</p>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Workflow className="h-4 w-4 text-primary" />
              Module Architecture Readiness
            </CardTitle>
            <CardDescription>
              Backend boundary and provider abstraction status
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-sm text-muted-foreground">
            <p>
              This studio module is wired into the Phase 0 multi-tenant backend
              architecture. External paid AI APIs and mock generation responses
              are intentionally disabled until Phase 1 provider adapters are
              configured.
            </p>
            <div className="flex items-center gap-2 rounded-lg border border-border bg-background/60 px-3 py-2 font-mono text-xs text-foreground">
              <Terminal className="h-3.5 w-3.5 text-primary" />
              <span>{apiEndpoint}</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-emerald-400" />
              Planned Capabilities
            </CardTitle>
            <CardDescription>
              Target workflows enabled on this foundation
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="space-y-2 text-sm text-muted-foreground">
              {capabilities.map((cap) => (
                <li key={cap} className="flex items-center gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-primary" />
                  <span>{cap}</span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
