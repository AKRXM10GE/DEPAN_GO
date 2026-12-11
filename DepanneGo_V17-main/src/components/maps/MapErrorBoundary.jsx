import React from 'react';

export default class MapErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { failed: false };
  }

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (this.state.failed) {
      return (
        <div className="map-wrapper">
          <div className="map-shell map-error">
            <span className="map-status">
              <i /> Carte momentanément indisponible
            </span>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
