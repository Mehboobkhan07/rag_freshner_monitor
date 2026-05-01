import Navbar from "./components/Navbar.jsx";
import Sidebar from "./components/Sidebar.jsx";
import AppRoutes from "./routes/AppRoutes.jsx";

export default function App() {
  return (
    <div className="app-shell">
      <Sidebar />
      <main className="main-shell">
        <Navbar />
        <section className="page-surface">
          <AppRoutes />
        </section>
      </main>
    </div>
  );
}

