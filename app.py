import os
import tempfile
from flask import Flask, request, jsonify, send_file
from werkzeug.utils import secure_filename
from predict_multi import predict_multi # Import your core segmentation function
from ImageUtitlities import ensemble_images # Import for final file handling

# --- Configuration ---
# Create a temporary directory for file operations
UPLOAD_FOLDER = os.path.join(tempfile.gettempdir(), 'flask_ct_uploads')
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {'nii', 'gz'} # Assuming NIfTI (.nii or .nii.gz) files

# --- Utility Functions ---

def allowed_file(filename):
    """Checks if a file extension is allowed."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- Flask Routes ---

@app.route('/', methods=['GET'])
def home():
    """Simple health check endpoint."""
    return "Organ Segmentation API is running."

@app.route('/segment', methods=['POST'])
def segment_image():
    """
    Accepts a CT file, processes it, and returns the segmented file.
    """
    # 1. Check for file in request
    if 'file' not in request.files:
        return jsonify({"error": "No file part in the request"}), 400
    
    file = request.files['file']
    
    # 2. Validate file
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
    
    if file and allowed_file(file.filename):
        # 3. Secure and save the uploaded file
        original_filename = secure_filename(file.filename)
        # Use a temporary, unique folder for each request to prevent clashes
        # The temporary folder will be inside the main UPLOAD_FOLDER
        request_dir = tempfile.mkdtemp(dir=app.config['UPLOAD_FOLDER'])
        
        # Ensure the filename ends with .nii.gz for nnUNet compatibility
        if not original_filename.endswith('.nii.gz'):
             # This is a basic fix; in production, you'd handle .nii files properly
            original_filename += '.gz' 
        
        file_path = os.path.join(request_dir, original_filename)
        file.save(file_path)
        
        # 4. Define paths for segmentation and temporary data
        # 'inplace' target means the segmented file will be in request_dir
        
        # --- nnUNet Configuration from inference-example.py ---
        # Note: Set 'device' to 'cpu' or ensure 'cuda' is available.
        # Ensure 'root_folder' and 'raw_temp_folder' are correctly set
        # for the environment where the Flask app will run.
        # Placeholder values are used here. Adjust as necessary.
        
        ROOT_FOLDER = r"C:\Users\hp\Documents\vscodeniteesh\majorProject\TrainedModel" # <--- **UPDATE THIS**
        # Using the request_dir for raw_temp_folder for isolation
        RAW_TEMP_FOLDER = request_dir 
        
        # 5. Execute Segmentation
        try:
            print(f"Starting segmentation for: {file_path}")
            
            # The 'predict_multi' function will handle breaking down, prediction, and ensembling.
            predict_multi(
                list_images=[file_path],
                target="inplace",
                root_folder=ROOT_FOLDER,
                raw_temp_folder=RAW_TEMP_FOLDER,
                modality="HQCT_SinlgeModel",
                organ_names="all",  # Specify individual organs (e.g., "liver", "bones") or use "all" for full organ segmentation.
                config="3d_fullres",  # Configuration setting (currently, "3d_fullres" is the only available option).
                num_worker_preprocessing=8,  # Adjust this based on the RAM available on your system.
                num_worker_saving=8,  # Adjust this based on the RAM available on your system.
                overwrite=True,  # If True, previously generated segmentation files will be overwritten.
                use_folds=(0,1,2,3,4),  # Recommended to use all folds for better accuracy, but you can select specific folds (e.g., (0, 1)).
                device="cpu",  # CUDA (GPU) is recommended for inference; CPU usage is not advised.
                perform_everything_on_gpu=True,  # Performs all operations on GPU for faster processing.
                clean_before=True,  # Cleans up any existing files in the temp folder before running.
                clean_after=False,  # If True, removes temporary segmentation files after processing.
                test_validity_of_data=True,  # Ensures that each input image is valid and readable.
                tile_step_size=0.5,  # Sliding window inference overlap; larger values make inference faster (default is recommended).
                use_gaussian=True,  # Gaussian post-processing; refer to nnUNet documentation for more details.
                use_mirroring=False,  # Enables test-time augmentation, which may increase inference time.
                allow_tqdm=False,  # Disables the progress bar.
                verbose=True,  # Enables verbose output for detailed logging.
                move_incomplete_segments=True,  # Moves incomplete segmentations in case of an error (useful for large datasets).
                break_down_large_images=True,  # Enables breaking down large images to handle them efficiently on machines with limited RAM.
                crop_to_foreground=True,  # Crops the image to the body contour before further processing.
                treshold_cm=200,  # If images are larger than 200 cm in the cranio-caudal direction, they will be split for faster processing. 200 cm means no splitting.
                num_workers_breaking=8,  # Number of workers for breaking large images; adjust based on your machine’s capacity.
                overwrite_ensembling=False,  # Controls whether existing ensemble segmentations should be overwritten.
                remove_broken_images_at_end=True,  # Deletes broken/incomplete images after inference.
                ensemble_every_organ_as_completed=False,  # Ensemble organs as they complete rather than waiting for the entire dataset to finish.
                long_image_paths=False,
            )
            
            # 6. Final Segmented File Location
            # Assuming 'predict_multi' is working correctly, the final segmented file 
            # (which is ensemble of all organs) is created in the same directory.
            # nnUNet typically saves with a structure like: 
            # original_name--organ_name--yzdnn.nii.gz
            # Since organ_names="all", the code will create multiple files.
            
            # A common use case is to ensemble the *final* segments into a single file 
            # if that's what the React app needs.
            
            # Find the generated segmented file(s).
            # We look for all segmentation files created 'inplace'
            segmented_files = [f for f in os.listdir(request_dir) if '--yzdnn.nii.gz' in f]
            
            if not segmented_files:
                 raise Exception("Segmentation completed, but no output file was found.")
            
            # For simplicity, we return the first segmented file found. 
            # In a multi-organ setup, you might zip them or return a multi-label file.
            output_filename = segmented_files[0]
            output_path = os.path.join(request_dir, output_filename)
            
            print(f"Segmentation successful. Sending file: {output_filename}")
            
            # 7. Send the file back for download
            return send_file(
                output_path,
                mimetype='application/gzip',
                as_attachment=True,
                download_name=output_filename
            )

        except Exception as e:
            print(f"Segmentation error: {e}")
            return jsonify({"error": f"Segmentation failed: {str(e)}"}), 500
        finally:
            # 8. Clean up the request-specific temporary directory
            import shutil
            shutil.rmtree(request_dir, ignore_errors=True)
            print(f"Cleaned up directory: {request_dir}")

    return jsonify({"error": "Invalid file type"}), 400

# --- Main Execution ---

if __name__ == '__main__':
    # Use 0.0.0.0 for access from other machines (like a React development server)
    # Be sure to set 'debug=False' in production
    app.run(host='0.0.0.0', port=5000, debug=True)