import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import EvaluatorApp from "./EvaluatorApp.jsx";

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <EvaluatorApp />
  </StrictMode>,
);
