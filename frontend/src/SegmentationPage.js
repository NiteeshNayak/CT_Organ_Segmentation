// Rename the file to src/SegmentationPage.js

import React, { useState } from 'react';
import axios from 'axios';
import './SegmentationUploader.css'; 

// The URL of your Flask backend's /segment endpoint
const API_URL = 'http://127.0.0.1:5000/segment'; 

// Change the function name from SegmentationUploader to SegmentationPage
const SegmentationPage = () => {
    // ... (Keep all the existing state and logic: selectedFile, handleFileChange, handleUpload) ...
    const [selectedFile, setSelectedFile] = useState(null);
    const [uploadStatus, setUploadStatus] = useState('initial'); 
    const [message, setMessage] = useState('');

    // (Existing handleFileChange function)
    const handleFileChange = (event) => {
        const file = event.target.files[0];
        if (file) {
            if (file.name.endsWith('.nii.gz')) {
                setSelectedFile(file);
                setUploadStatus('initial');
                setMessage(`File selected: ${file.name}`);
            } else {
                setSelectedFile(null);
                setUploadStatus('error');
                setMessage('Invalid file type. Please select a .nii.gz file.');
            }
        }
    };
    
    // (Existing handleUpload function)
    const handleUpload = async () => {
        if (!selectedFile) {
            setMessage('Please select a file first.');
            return;
        }

        setUploadStatus('uploading');
        setMessage('Uploading file and starting segmentation... This may take a moment.');

        const formData = new FormData();
        formData.append('file', selectedFile);

        try {
            const response = await axios.post(
                API_URL, 
                formData, 
                {
                    headers: { 'Content-Type': 'multipart/form-data', },
                    responseType: 'blob', 
                }
            );

            const contentDisposition = response.headers['content-disposition'];
            let fileName = 'segmented_output.nii.gz'; 

            if (contentDisposition) {
                const match = contentDisposition.match(/filename="(.+?)"/);
                if (match && match[1]) {
                    fileName = match[1];
                }
            }

            const url = window.URL.createObjectURL(new Blob([response.data]));
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', fileName);
            document.body.appendChild(link);
            link.click();
            link.remove();
            window.URL.revokeObjectURL(url); 

            setUploadStatus('success');
            setMessage(`Segmentation complete! Downloaded file: ${fileName}`);

        } catch (error) {
            setUploadStatus('error');
            setMessage(`Segmentation failed. Error: ${error.message}. Check the backend logs.`);
            console.error('Upload/Segmentation Error:', error);
            
            if (error.response && error.response.data instanceof Blob && error.response.data.type.includes('json')) {
                const text = await error.response.data.text();
                try {
                    const errorJson = JSON.parse(text);
                    setMessage(`Segmentation failed. Server error: ${errorJson.error || 'Unknown error'}`);
                } catch {
                }
            }
        } finally {
            setSelectedFile(null); 
        }
    };

    // The return block is the same as your old component's return block
    return (
        <div className="segmentation-container">
            <h1>CT Organ Segmentation Scan</h1> 
            <p className="description">
                Upload a CT scan in NIfTI format (.nii.gz) for automated multi-organ segmentation using deep learning.
            </p>

            <div className="file-input-area">
                <input 
                    type="file" 
                    id="file-upload" 
                    onChange={handleFileChange} 
                    accept=".nii,.nii.gz"
                    style={{ display: 'none' }}
                />
                
                <button 
                    className="select-file-button"
                    onClick={() => document.getElementById('file-upload').click()}
                >
                    {selectedFile ? `Change File (${selectedFile.name})` : 'Select CT Scan File'}
                </button>
            </div>

            {selectedFile && (
                <button 
                    className="upload-button"
                    onClick={handleUpload} 
                    disabled={uploadStatus === 'uploading'}
                >
                    {uploadStatus === 'uploading' ? 'Processing...' : 'Start Segmentation'}
                </button>
            )}

            <div className={`status-message ${uploadStatus}`}>
                {message && <p>{message}</p>}
            </div>

            {uploadStatus === 'uploading' && (
                <div className="loader"></div> 
            )}

            <div className="note">
                <p>Note: Processing time depends on the image size and server load.</p>
            </div>
        </div>
    );
};

// Export the renamed component
export default SegmentationPage;