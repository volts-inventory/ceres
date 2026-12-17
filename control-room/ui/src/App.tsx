import { createBrowserRouter, Link, Navigate, NavLink, Outlet, ScrollRestoration, useLocation } from "react-router-dom";
import Home from "./pages/Home";
import Run from "./pages/Run";
import Session from "./pages/Session";
import FileView from "./pages/FileView";
import Learning from "./pages/Learning";
import Compare from "./pages/Compare";
import NewRun from "./pages/NewRun";
import Settings from "./pages/Settings";
import AnswerPage from "./pages/AnswerPage";
import { ToastProvider } from "./components/bits";
import { useStore, useTitleAlert } from "./store";
import "./v2.css";

const ICONS: Record<string, JSX.Element> = {
  runs: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><circle cx="12" cy="12" r="3" /><path d="M12 3v3M12 18v3M3 12h3M18 12h3" /></svg>,
  compare: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><path d="M3 7h18M3 12h12M3 17h16" /><circle cx="21" cy="7" r="1" /><circle cx="15" cy="12" r="1" /><circle cx="19" cy="17" r="1" /></svg>,
  settings: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><circle cx="12" cy="12" r="3" /><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1" /></svg>,
  learning: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><path d="M4 5h7a2 2 0 0 1 2 2v12a2 2 0 0 0-2-2H4zM20 5h-7a2 2 0 0 0-2 2v12a2 2 0 0 1 2-2h7z" /></svg>,
};

function Layout() {
  const loc = useLocation();
  const sheet = /^\/runs\/[^/]+(\/s\/[^/]+)?\/?$/.test(loc.pathname);
  const home = useStore("home");
  const waiting = (home?.questionsAll || []).filter((q: { answered: boolean }) => !q.answered).length;
  useTitleAlert(waiting);
  return (
    <ToastProvider>
      <div className={`shell ${sheet ? "sheet" : ""}`}>
      <header className="top">
        <Link to="/" className="brand"><i /><b>Ceres</b><span className="hide-sm">control room</span></Link>
        <nav className="nav" aria-label="Main">
          <NavLink to="/" end>Runs</NavLink>
          <NavLink to="/compare">Compare</NavLink>
          <NavLink to="/learning">Learning</NavLink>
          <NavLink to="/settings">Settings</NavLink>
        </nav>
        <Link to="/new" className="btn sm">+ New run</Link>
      </header>
      <Outlet />
      <nav className="tabbar" aria-label="Main">
        <NavLink to="/" end>{ICONS.runs}Runs</NavLink>
        <NavLink to="/compare">{ICONS.compare}Compare</NavLink>
        <NavLink to="/learning">{ICONS.learning}Learning</NavLink>
        <NavLink to="/settings">{ICONS.settings}Settings</NavLink>
      </nav>
      <ScrollRestoration />
      </div>
    </ToastProvider>
  );
}

export const router = createBrowserRouter([
  {
    element: <Layout />,
    children: [
      { path: "/", element: <Home /> },
      { path: "/new", element: <NewRun /> },
      { path: "/compare", element: <Compare /> },
      { path: "/settings", element: <Settings /> },
      { path: "/learning", element: <Learning /> },
      { path: "/library", element: <Navigate to="/learning" replace /> },
      { path: "/records", element: <Navigate to="/learning" replace /> },
      { path: "/runs/:name", element: <Run /> },
      { path: "/runs/:name/answer", element: <AnswerPage /> },
      { path: "/runs/:name/s/:sid", element: <Session /> },
      { path: "/runs/:name/file", element: <FileView /> },
      { path: "/file", element: <FileView /> },
      { path: "*", element: <main className="page"><div className="card empty">Nothing here. <Link className="btn" to="/">All runs</Link></div></main> },
    ],
  },
]);
