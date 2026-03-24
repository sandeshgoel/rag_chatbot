import React from 'react';
import './DocumentsModal.css';

function DocumentsModal({ close, documents }) {
    const formatSize = (bytes) => {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    };

    return (
        <div className="modal-overlay">
            <div className="modal-card documents-modal">
                <div className="modal-header">
                    <h3>Documents</h3>
                    <button className="close-btn" onClick={close}>×</button>
                </div>

                <div className="modal-body">
                    {documents.length === 0 ? (
                        <p className="no-docs">No documents found.</p>
                    ) : (
                        <div className="table-container">
                            <table className="docs-table">
                                <thead>
                                    <tr>
                                        <th>Filename</th>
                                        <th>Size</th>
                                        <th>Pages</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {documents.map((doc, index) => (
                                        <tr key={index}>
                                            <td title={doc.filename}>{doc.filename}</td>
                                            <td>{formatSize(doc.size_bytes)}</td>
                                            <td>{doc.pages}</td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    )}
                </div>

                <div className="modal-footer">
                    <button className="save-btn" onClick={close}>Close</button>
                </div>
            </div>
        </div>
    );
}

export default DocumentsModal;
