import { useEffect, useState } from "react";
import { Routes, Route } from "./router";
import Index from "./pages/Index";
import Login from "./pages/Login";
import Events from "./pages/Events";
import Discover from "./pages/Discover";

/** Public discovery routes plus the authenticated catalogue management area. */
export default function App() {
  const [path, setPath] = useState(window.location.pathname);

  useEffect(() => {
    const onPop = () => setPath(window.location.pathname);
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  return (
    <Routes path={path}>
      <Route path="/" element={<Index />} />
      <Route path="/discover" element={<Discover />} />
      <Route path="/events" element={<Discover />} />
      <Route path="/login" element={<Login />} />
      <Route path="/manage" element={<Events />} />
      <Route path="*" element={<Index />} />
    </Routes>
  );
}
