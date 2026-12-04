import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";

import {
  fetchAIModels,
  fetchProviderCredentials,
  type AIModelSummary,
  type ProviderCredentialStatusSummary,
} from "@/lib/api-client";

export function pickPreferredModelKey(
  models: AIModelSummary[],
  credentials: ProviderCredentialStatusSummary[],
  fallbackKey: string,
): string {
  const configuredPaid = models.find((model) => {
    const cred = credentials.find((c) => c.provider_id === model.provider_id);
    return Boolean(cred?.requires_api_key && cred?.is_configured);
  });
  if (configuredPaid) {
    return configuredPaid.model_key;
  }

  const freeReal = models.find((model) => {
    const cred = credentials.find((c) => c.provider_id === model.provider_id);
    return cred
      ? !cred.requires_api_key &&
          cred.is_configured &&
          !model.model_key.startsWith("mock-")
      : false;
  });
  if (freeReal) {
    return freeReal.model_key;
  }

  const freeLocal = models.find((model) => {
    const cred = credentials.find((c) => c.provider_id === model.provider_id);
    return cred ? !cred.requires_api_key && cred.is_configured : false;
  });
  if (freeLocal) {
    return freeLocal.model_key;
  }

  return models[0]?.model_key ?? fallbackKey;
}

export function useStudioModels(
  modality: string,
  fallbackKey: string,
  workspaceId: string | null,
  authToken: string | null,
  excludeModelKey?: string,
) {
  const [selectedKey, setSelectedKey] = useState<string | null>(null);

  const { data: allModels = [] } = useQuery({
    queryKey: ["ai-models", authToken],
    queryFn: () => fetchAIModels(authToken as string),
    enabled: Boolean(authToken),
  });

  const { data: credentials = [] } = useQuery({
    queryKey: ["provider-credentials", workspaceId],
    queryFn: () =>
      fetchProviderCredentials(workspaceId as string, authToken as string),
    enabled: Boolean(workspaceId && authToken),
  });

  const modalityModels = useMemo(
    () =>
      allModels.filter(
        (m) => m.modality === modality && m.model_key !== excludeModelKey,
      ),
    [allModels, modality, excludeModelKey],
  );

  const modelKey = useMemo(() => {
    if (
      selectedKey &&
      modalityModels.some((m) => m.model_key === selectedKey)
    ) {
      return selectedKey;
    }
    if (modalityModels.length > 0 && credentials.length > 0) {
      return pickPreferredModelKey(modalityModels, credentials, fallbackKey);
    }
    return fallbackKey;
  }, [selectedKey, modalityModels, credentials, fallbackKey]);

  return {
    modelKey,
    setModelKey: setSelectedKey,
    models: modalityModels,
    allModels,
    credentials,
  };
}
