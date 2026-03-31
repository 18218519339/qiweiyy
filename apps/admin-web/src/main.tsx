import React from "react";
import ReactDOM from "react-dom/client";
import { App } from "antd";
import Dashboard from "./pages/Dashboard";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App>
      <Dashboard />
    </App>
  </React.StrictMode>,
);
