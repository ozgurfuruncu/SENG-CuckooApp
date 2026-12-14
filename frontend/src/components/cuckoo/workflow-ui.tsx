import { useEffect, useState, type ReactNode } from "react";
import type { ClientResult } from "@/api/client";
import { toUiError } from "@/api/errors";
import type { TaskSummary } from "@/api/workflow";
import type { Task } from "@/mock/types";
import { Button, Notice } from "./ui";

/** Adapt the wire task to the existing card and summary presentation. */
export function toTaskView(task: TaskSummary): Task {
  return {
    ...task,
    ownerId: task.employerId,
    assignedTaskTakerId: task.assignedWorkerId ?? null,
    requestedBy: task.requestedBy ?? null,
    lastReviewNote: null,
  };
}

export function useWorkflowQuery<T>(load: () => Promise<ClientResult<T>>) {
  const [version, setVersion] = useState(0);
  const [result, setResult] = useState<ClientResult<T> | null>(null);
  const [pending, setPending] = useState(true);

  useEffect(() => {
    let active = true;
    void load().then((response) => {
      if (active) {
        setResult(response);
        setPending(false);
      }
    });
    return () => {
      active = false;
    };
  }, [load, version]);

  return {
    result,
    pending,
    refresh: () => {
      setPending(true);
      setVersion((previous) => previous + 1);
    },
  };
}

export function WorkflowResult<T>({
  result,
  refresh,
  children,
}: {
  result: ClientResult<T> | null;
  refresh: () => void;
  children: (data: T) => ReactNode;
}) {
  if (!result) return <p role="status">Görev bilgileri yükleniyor…</p>;
  if (!result.ok)
    return (
      <Notice
        tone="error"
        title={toUiError(result.failure).message}
        action={<Button variant="outline" onClick={refresh}>Tekrar dene</Button>}
      />
    );
  return children(result.data);
}
