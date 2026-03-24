import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'

const initApp = async () => {
  let apiUrl = "http://localhost:5678";
  try {
    const res = await fetch('/config.json');
    const config = await res.json();
    apiUrl = config.apiUrl;
  } catch (err) {
    console.error("Failed to load config.json, using default", err);
  }

  createRoot(document.getElementById('root')).render(
    <StrictMode>
      <App apiUrl={apiUrl} />
    </StrictMode>
  );
};

initApp();
