import React, { useEffect, useState } from "react";
import { api } from "./api/client";
import { Layout, type NavTab } from "./components/Layout";
import { CircleMatePage } from "./pages/CircleMatePage";
import { CircleWorkspacePage } from "./pages/CircleWorkspacePage";
import { HomeDiscoveryPage } from "./pages/HomeDiscoveryPage";
import { PulseAndPilotPage } from "./pages/PulseAndPilotPage";
import { ResearchPage } from "./pages/ResearchPage";
import type { Campus, CircleDetail, HealthResponse, MealWindow } from "./types/swiggy";

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<NavTab>("discover");
  const [campuses, setCampuses] = useState<Campus[]>([]);
  const [selectedCampusId, setSelectedCampusId] = useState("campus-iitb");
  const [mealWindows, setMealWindows] = useState<MealWindow[]>([]);
  const [circles, setCircles] = useState<CircleDetail[]>([]);
  const [selectedCircleCode, setSelectedCircleCode] = useState<string | null>(null);
  const [workspaceMode, setWorkspaceMode] = useState<"create" | "view">("view");
  const [circleDraft, setCircleDraft] = useState<Record<string, unknown> | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);

  useEffect(() => {
    Promise.all([api.getHealth(), api.getCampuses(), api.getMealWindows()])
      .then(([h, cList, mw]) => {
        setHealth(h);
        setCampuses(cList);
        setMealWindows(mw);
        if (cList.length > 0) {
          setSelectedCampusId((prev) =>
            cList.some((c) => c.id === prev) ? prev : cList[0].id
          );
        }
      })
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    let active = true;
    api
      .getCircles(selectedCampusId)
      .then((list) => {
        if (!active) return;
        setCircles(list);
        if (list.length > 0) {
          setSelectedCircleCode((prev) =>
            list.some((c) => c.circle_code === prev) ? prev : list[0].circle_code
          );
        } else {
          setSelectedCircleCode(null);
        }
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, [selectedCampusId]);

  const currentCampus = campuses.find((c) => c.id === selectedCampusId);

  const handleOpenCircle = (code: string) => {
    setSelectedCircleCode(code);
    setWorkspaceMode("view");
    setActiveTab("workspace");
  };

  const handleCircleUpdated = (updated: CircleDetail) => {
    setCircles((prev) => {
      const exists = prev.some((c) => c.id === updated.id);
      return exists ? prev.map((c) => (c.id === updated.id ? updated : c)) : [updated, ...prev];
    });
    setSelectedCircleCode(updated.circle_code);
  };

  return (
    <Layout
      activeTab={activeTab}
      onSelectTab={setActiveTab}
      campuses={campuses}
      selectedCampusId={selectedCampusId}
      onSelectCampus={setSelectedCampusId}
      health={health}
      activeCircleCode={selectedCircleCode}
    >
      {activeTab === "discover" && (
        <HomeDiscoveryPage
          campus={currentCampus}
          circles={circles}
          mealWindows={mealWindows}
          onOpenCreateCircle={() => {
            setWorkspaceMode("create");
            setActiveTab("workspace");
          }}
          onOpenCircle={handleOpenCircle}
          onJoinByCode={handleOpenCircle}
          onOpenCircleMate={() => setActiveTab("circlemate")}
        />
      )}

      {activeTab === "workspace" && (
        <CircleWorkspacePage
          campus={currentCampus}
          mealWindows={mealWindows}
          circles={circles}
          selectedCircleCode={selectedCircleCode}
          initialMode={workspaceMode}
          circleDraft={circleDraft}
          onSelectCircle={(code) => {
            setSelectedCircleCode(code);
            setWorkspaceMode("view");
          }}
          onCircleCreatedOrUpdated={handleCircleUpdated}
        />
      )}

      {activeTab === "circlemate" && (
        <CircleMatePage
          campusId={selectedCampusId}
          activeCircleCode={selectedCircleCode}
          onApplyCircleDraft={(draft) => {
            setCircleDraft(draft);
            setWorkspaceMode("create");
            setActiveTab("workspace");
          }}
        />
      )}

      {activeTab === "insights" && (
        <PulseAndPilotPage campuses={campuses} selectedCampusId={selectedCampusId} />
      )}

      {activeTab === "research" && <ResearchPage />}
    </Layout>
  );
};

export default App;
