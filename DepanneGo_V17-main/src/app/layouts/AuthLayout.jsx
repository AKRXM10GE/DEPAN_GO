import React from 'react';
import { PageHeader } from './AppLayout.jsx';

export default function AuthLayout({ title, backTarget, children }) {
  return (
    <div className="auth-wrapper">
      <PageHeader title={title} backTarget={backTarget} />
      <div className="page auth-page">{children}</div>
    </div>
  );
}
