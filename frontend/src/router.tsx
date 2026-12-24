import { createRootRoute, createRoute, createRouter } from "@tanstack/react-router";
import { useEffect } from "react";
import { Home } from "./pilot/Home";
import { Account, RegisterProfile, returnPath } from "./pilot/Account";
import { Shell, SwitchWorkspace } from "./pilot/Shell";
import { landing, requiredRole, SessionProvider, useSession } from "./pilot/client";
import { Applications, Listings } from "./pilot/Lists";
import { TaskForm } from "./pilot/TaskForm";
import { TaskView } from "./pilot/TaskView";
import { Messages } from "./pilot/Messages";

function Redirect({ to }: { to: string }) {
  useEffect(() => location.replace(to), [to]);
  return (
    <p role="status" className="page">
      Yönlendiriliyor…
    </p>
  );
}
function Screen() {
  const { profile, activeRole, registeredRoles } = useSession();
  const [page, id, action] = location.pathname.slice(1).split("/");
  if (!page) return activeRole ? <Redirect to={landing(activeRole)} /> : <Home />;
  if (page === "employer" || page === "taker") {
    const target =
      id === "profile"
        ? "/profile"
        : id === "find"
          ? "/tasks"
          : id === "tasks" && action && /^[a-z0-9-]+$/i.test(action)
            ? action === "new"
              ? "/create"
              : "/tasks/" + action
            : page === "employer"
              ? "/mine"
              : "/mine?scope=assigned";
    return <Redirect to={target} />;
  }
  if (["signin", "signup", "recover"].includes(page)) return <Account page={page} />;
  if (!profile)
    return <Redirect to={"/signin?next=" + encodeURIComponent(location.pathname + location.search)} />;
  const required = requiredRole(location.pathname + location.search);
  if (required && activeRole !== required) return <SwitchWorkspace role={required} />;
  if (page === "profile" && id === "new") {
    const target = activeRole === "CREATE" ? "TAKE" : "CREATE";
    if (activeRole && registeredRoles.includes(target)) {
      const next = returnPath();
      const resume = next && (requiredRole(next) === activeRole || /^\/tasks\/[a-z0-9-]+(?:[?#]|$)/i.test(next));
      return <Redirect to={resume ? next : landing(activeRole)} />;
    }
    return <RegisterProfile role={target} />;
  }
  if (page === "profile") return <Account page="profile" />;
  if (page === "create") return <TaskForm />;
  if (page === "tasks" && !id) return <Listings />;
  if (page === "mine") return <Listings mine />;
  if (page === "applications") return <Applications />;
  if (page === "messages") return <Messages id={id} />;
  if (page === "tasks" && id && /^[a-z0-9-]+$/i.test(id))
    return <TaskView id={id} edit={action === "edit"} />;
  return (
    <div className="page">
      <h1>Sayfa bulunamadı</h1>
      <a className="link" href="/">
        Ana sayfaya dön
      </a>
    </div>
  );
}
const root = createRootRoute({
  component: () => (
    <SessionProvider>
      <Shell>
        <Screen />
      </Shell>
    </SessionProvider>
  ),
});
const routeTree = root.addChildren([
  createRoute({ getParentRoute: () => root, path: "/" }),
  createRoute({ getParentRoute: () => root, path: "$" }),
]);
export const router = createRouter({ routeTree });
