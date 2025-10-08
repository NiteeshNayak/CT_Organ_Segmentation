import React from 'react';
import './App.css'; 
import SegmentationPage from './SegmentationPage'; // Import the renamed component

// This is the new logo component based on your reference image
const Header = () => (
    <header className="app-header">
        <div className="logo-container">
            {/* You can replace this with an actual SVG/PNG logo for your app */}
            <span className="logo-icon">🧠</span> 
            <span className="app-name">OrganSeg AI</span>
        </div>
        <div className="platform-name">
            CT Segmentation Platform
        </div>
    </header>
);

function App() {
  return (
    <div className="App">
      <Header />
      <SegmentationPage />
    </div>
  );
}

export default App;