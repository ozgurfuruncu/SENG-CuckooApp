import { useState, useRef, useEffect } from "react";
import { ArrowUpRight, UserRound } from "lucide-react";
import { api, useSession } from "./client";
import { categories, date, money, statuses, type Task } from "./domain";
import { Confirm, Empty, post, useAction, useResource } from "./shared";

interface Conversation extends Pick<Task, "category" | "city" | "status" | "budgetKurus"> {
  taskId: string;
  title: string;
  peerName: string;
  peerId: string;
  hasAvatar: boolean;
  unread: number;
  readOnly: boolean;
}

function ConversationHeader({ conversation: c, inbox = false }: { conversation: Conversation; inbox?: boolean }) {
  const [failed, setFailed] = useState(false);
  const Heading = inbox ? "h2" : "h1";
  const title = <>{c.title} <ArrowUpRight aria-hidden="true" /></>;
  return (
    <header className="conversation-header">
      <div className="conversation-peer">
        {c.hasAvatar && !failed ? (
          <img className="portrait" loading="lazy" alt="" src={"/api/v1/profiles/" + c.peerId + "/avatar"}
            onError={() => setFailed(true)} />
        ) : (
          <span className="portrait" aria-hidden="true"><UserRound /></span>
        )}
        <div>
          <strong>{c.peerName}</strong>
          <small>{categories[c.category]}</small>
        </div>
        {inbox && c.unread > 0 && <span className="pill success">{c.unread} yeni</span>}
      </div>
      <div className="conversation-task">
        <Heading>
          <a className="link" href={(inbox ? "/messages/" : "/tasks/") + c.taskId}>{title}</a>
        </Heading>
        <small>{c.city} · {money(c.budgetKurus)} · {statuses[c.status]}</small>
        {inbox && <a className="link" href={"/tasks/" + c.taskId}>Görev ayrıntıları</a>}
      </div>
    </header>
  );
}
interface Message {
  id: number;
  senderId: string;
  createdAt: string;
  text: string;
}
export function Messages({ id }: { id?: string }) {
  const { data, state } = useResource<Conversation[]>("/me/conversations", 10000);
  const active = data?.find((c) => c.taskId === id);
  return (
    <div className="page narrow stack">
      {id ? (
        <a className="link" href="/messages">
          ← Tüm mesajlar
        </a>
      ) : (
        <h1>Mesajlar</h1>
      )}
      {state}
      {id ? (
        active ? (
          <Thread key={active.taskId} conversation={active} />
        ) : (
          data && <div className="notice">Bu konuşmaya artık erişilemiyor.</div>
        )
      ) : (
        data?.map((c) => (
          <article className="panel chat-link" key={c.taskId}>
            <ConversationHeader conversation={c} inbox />
          </article>
        ))
      )}
      {!id && data?.length === 0 && (
        <Empty title="Henüz mesajın yok">Bir görev için seçim yapıldığında özel konuşma burada açılır.</Empty>
      )}
    </div>
  );
}
function Thread({ conversation: c }: { conversation: Conversation }) {
  const { profile } = useSession();
  const path = "/tasks/" + c.taskId + "/messages";
  const { data, state, retry } = useResource<Message[]>(path, 5000);
  const { run, busy, feedback } = useAction(retry);
  const [text, setText] = useState("");
  const [older, setOlder] = useState<Message[]>([]);
  const [end, setEnd] = useState(false);
  const log = useRef<HTMLDivElement>(null);
  const key = useRef("");
  const latest = data?.[0]?.id;
  useEffect(() => {
    if (!data) return;
    setOlder((previous) => Array.from(new Map([...previous, ...data].map((m) => [m.id, m])).values()));
  }, [data]);
  useEffect(() => {
    if (!latest || document.hidden) return;
    if (log.current) log.current.scrollTop = log.current.scrollHeight;
    void post(path + "/read", { through: latest })
      .then(() => window.dispatchEvent(new Event("read")))
      .catch(() => {});
  }, [latest, path]);
  if (!data) return state;
  const all = Array.from(new Map([...data, ...older].map((m) => [m.id, m])).values()).sort(
    (a, b) => a.id - b.id,
  );
  return (
    <section className="panel stack">
      <ConversationHeader conversation={c} />
      {state}
      {!end && data.length === 40 && (
        <button
          className="btn secondary small"
          disabled={busy}
          onClick={() =>
            run(async () => {
              const previous = await api<Message[]>(path + "?before=" + all[0].id);
              setOlder((current) => [...current, ...previous]);
              setEnd(previous.length < 40);
            })
          }
        >
          Önceki mesajları göster
        </button>
      )}
      <div className="chat-log" ref={log} role="log" aria-label="Mesajlar">
        {!all.length && (
          <p className="muted">Buluşma zamanını ve çekim ayrıntılarını burada netleştirebilirsin.</p>
        )}
        {all.map((m) => (
          <section className={"bubble " + (profile?.id === m.senderId ? "own" : "")} key={m.id}>
            <p className="pre">{m.text}</p>
            <small>{date(m.createdAt)}</small>
            {profile?.id !== m.senderId && (
              <Confirm
                label="Bildir"
                subtle
                disabled={busy}
                reason
                title="Mesajı bildir"
                description="Pilot sorumlusu bu mesajı ve gerekçeni inceleyebilir."
                confirm={(reason) =>
                  run(async () => {
                    await post(path + "/" + m.id + "/report", { reason });
                  }, "Bildirim alındı.")
                }
              />
            )}
          </section>
        ))}
      </div>
      {feedback}
      {c.readOnly ? (
        <p className="notice">Görev tamamlandığı için konuşma kapandı.</p>
      ) : (
        <form
          className="chat-compose"
          onSubmit={(e) => {
            e.preventDefault();
            if (!text.trim()) return;
            void run(async () => {
              key.current ||= crypto.randomUUID();
              await post(path, { text: text.trim(), clientId: key.current });
              key.current = "";
              setText("");
            });
          }}
        >
          <input
            aria-label="Mesaj"
            placeholder="Mesaj yaz…"
            maxLength={2000}
            value={text}
            disabled={busy}
            onChange={(e) => {
              setText(e.target.value);
              key.current = "";
            }}
          />
          <button className="btn" disabled={!text.trim() || busy}>
            Gönder
          </button>
        </form>
      )}
      <small>İptalde erişim kapanır. Mesajlar görev kapandıktan 30 gün sonra silinir.</small>
    </section>
  );
}
