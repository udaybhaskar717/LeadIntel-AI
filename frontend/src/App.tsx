import { BrowserRouter, Routes, Route } from "react-router-dom";
import LandingPage from "./pages/LandingPage";
import WorkspacePage from "./pages/WorkspacePage";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route
          path="/workspace"
          element={<WorkspacePage />}
        />
        <Route
          path="/architecture"
          element={<div>Agent architecture — Coming next</div>}
        />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
