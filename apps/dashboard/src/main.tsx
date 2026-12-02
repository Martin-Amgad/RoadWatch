import { StrictMode, useEffect } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter, useLocation } from 'react-router-dom';
import '@fontsource-variable/inter';
import './styles/tokens.css';
import './styles/base.css';
import { App } from './App';
import { configuredApiBaseUrl } from './api/client';
import { StaffSession } from './state/StaffSession';
import { ToastProvider } from './state/ToastContext';

/** Scroll to top on page change (but not when only the query string or hash changes). */
function ScrollToTop() {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  return null;
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <ScrollToTop />
      <ToastProvider>
        <StaffSession apiBaseUrl={configuredApiBaseUrl()}>
          <App />
        </StaffSession>
      </ToastProvider>
    </BrowserRouter>
  </StrictMode>,
);
