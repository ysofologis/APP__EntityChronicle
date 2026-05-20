import React from 'react';
import { IonApp, IonRouterOutlet, IonSplitPane, setupIonicReact } from '@ionic/react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';

import Sidebar from './components/Sidebar';
import DashboardPage from './pages/DashboardPage';
import EntityList from './pages/EntityList';
import EntityDetail from './pages/EntityDetail';
import SearchPage from './pages/SearchPage';
import ImportPage from './pages/ImportPage';
import EntityGraphPage from './pages/EntityGraphPage';
import SchedulerPage from './pages/SchedulerPage';

/* Core CSS required for Ionic to work */
import '@ionic/react/css/core.css';

/* Basic CSS for apps built with Ionic */
import '@ionic/react/css/normalize.css';
import '@ionic/react/css/structure.css';
import '@ionic/react/css/typography.css';

setupIonicReact({
  mode: 'md',
});

const App: React.FC = () => (
  <IonApp>
    <BrowserRouter>
      <IonSplitPane contentId="main">
        <Sidebar />
        <IonRouterOutlet id="main">
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/entities" element={<EntityList />} />
            <Route path="/entities/:id" element={<EntityDetail />} />
            <Route path="/graph" element={<EntityGraphPage />} />
            <Route path="/search" element={<SearchPage />} />
            <Route path="/import" element={<ImportPage />} />
            <Route path="/scheduler" element={<SchedulerPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </IonRouterOutlet>
      </IonSplitPane>
    </BrowserRouter>
  </IonApp>
);

export default App;
