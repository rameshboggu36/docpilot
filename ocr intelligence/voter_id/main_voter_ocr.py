from .voterid_regions import detect_voterid_regions
from .direction import find_directions
from .ocr_img_preprocess import get_ocr_img
from .ocr_inference import perform_ocr
from .ocr_inference import clean_ocr_results
from .additional_functions import get_output_dictionaries
from .additional_functions import get_imgs_from_pdf

import os
import base64
import pandas as pd
from PIL import Image, ImageSequence
from io import BytesIO
import numpy as np
import cv2
import pytz
from datetime import datetime




def run_voterid_ocr(voter_yolo, ocr, pincode_dict: dict, img: np.ndarray, filename: str):
    """
    Main function for running Voter ID OCR

    Parameters
    ----------
    voter_yolo
        Yolov5 model for voter ID regions
    
    ocr
        PaddleOCR instance

    pincode_dict : dict
        Dictionary of pincodes and region details

    img : np.ndarray
        Input BGR image

    filename : str
        Name of image

    Returns
    ----------
    api_output_dict : dict
        Dictionary that contains API-specific fields
    
    dev_output_dict : dict
        Dictionary containing values for everything (yolo and ocr)
    """
    ocr_dict = {}
    text_dict = {}
    remarks = "No regions detected"

    # timers
    start_time = datetime.now(pytz.timezone('Asia/Kolkata')).strftime("%Y-%m-%d %H:%M:%S")
    timer = cv2.TickMeter()
    timer.start()


    # find yolo regions
    det_df = detect_voterid_regions(img, voter_yolo)

    if not det_df.empty:
        # find the direction of the fields
        det_df, remarks = find_directions(det_df)

        # get the preprocessed image for ocr, and it's modified coordinates
        ocr_img, region_dict = get_ocr_img(img, det_df)

        if region_dict is not None:
            # perform ocr on the image
            ocr_dict = perform_ocr(ocr_img, region_dict, ocr)

            # ocr text postprocessing
            text_dict = clean_ocr_results(ocr_dict, pincode_dict)

    

    # get the output dictionaries
    api_output_dict, dev_output_dict = get_output_dictionaries(filename, det_df, remarks, \
                                                               ocr_dict, text_dict)
    

    # end timers
    end_time = datetime.now(pytz.timezone('Asia/Kolkata')).strftime("%Y-%m-%d %H:%M:%S")
    timer.stop()


    # add the times to the dictionaries
    dev_output_dict["processing_time"] = timer.getTimeSec()
    api_output_dict["PROCESS_TIME"] = timer.getTimeSec()
    api_output_dict["API_START_TIME"] = start_time
    api_output_dict["API_END_TIME"] = end_time


    return api_output_dict, dev_output_dict



def voter_ocr_function(ref_id: str, doc_name: str, img_base64_str: str, \
                       pincode_dict: dict, vid_yolo: object, ocr: object):
    # list to store results
    list_of_dev_dicts = []
    list_of_api_dicts = []
    # final_df = pd.DataFrame(columns = ["REF_NO", "FILENAME", "PROCESS_TIME", "API_START_TIME", \
    #                                    "API_END_TIME", "ID", "ID_OCR_CONF", "ID_YOLO_CONF", \
    #                                    "NAME", "NAME_OCR_CONF", "NAME_YOLO_CONF", \
    #                                    "RELATION_NAME", "RELATION_TYPE", "RELATION_OCR_CONF", \
    #                                    "RELATION_YOLO_CONF", "GENDER", "GENDER_OCR_CONF", "GENDER_YOLO_CONF", \
    #                                    "DOB", "AGE_SCAN", "AGE_DATE", "DOB_OCR_CONF", "DOB_YOLO_CONF", \
    #                                    "ADDRESS", "HOUSE_NO", "PINCODE", "STREET_ADDRESS", "DISTRICT", \
    #                                    "ADDRESS_OCR_CONF", "ADDRESS_YOLO_CONF", "ISSUEDATE", \
    #                                    "ISSUEDATE_OCR_CONF", "ISSUEDATE_YOLO_CONF"])


    ### Code Execution ###
    #------------------------- PDFs -------------------------#
    if doc_name.lower().endswith(".pdf"):
        # convert pdf pages to list of images
        list_of_imgs = get_imgs_from_pdf(img_base64_str, doc_name)

        if list_of_imgs:
            for count, list_elem in enumerate(list_of_imgs):
                # unpack name and image array
                filename, img_arr = list_elem

                # run voterid ocr
                api_dict, dev_dict = run_voterid_ocr(vid_yolo, ocr, pincode_dict,\
                                                     img_arr, filename)
                
                list_of_api_dicts.append(api_dict)
                list_of_dev_dicts.append(dev_dict)



    #------------------------- TIFF Images -------------------------#
    elif doc_name.lower().endswith((".tif", ".tiff")):
        # convert string to bytes
        encoded_data = img_base64_str.encode('ascii')
        decoded_data = base64.b64decode(encoded_data)
        im_file = BytesIO(decoded_data)

        # use PIL to load the tiff file
        tiff_img = Image.open(im_file)

        # iterate through the images from the tiff file
        for count, page in enumerate(ImageSequence.Iterator(tiff_img)):
            # convert from PIL to OpenCV
            img_page = page.convert("RGB")
            img_arr = np.array(img_page)
            img_arr = cv2.cvtColor(img_arr, cv2.COLOR_RGB2BGR)

            # get modified filename
            filename = os.path.splitext(os.path.basename(doc_name))[0]
            filename = f"{filename}_tiff_page_{count}.jpg"

            # run voter id ocr
            api_dict, dev_dict = run_voterid_ocr(vid_yolo, ocr, pincode_dict, \
                                                 img_arr, filename)
            
            list_of_api_dicts.append(api_dict)
            list_of_dev_dicts.append(dev_dict)



    #------------------------- Images -------------------------#
    elif doc_name.lower().endswith((".png", ".jpg", ".jpeg")):
        # convert string to bytes
        encoded_data = img_base64_str.encode('ascii')
        decoded_data = base64.b64decode(encoded_data)

        # load image into array
        img_arr = np.frombuffer(decoded_data, dtype = np.uint8)
        input_img = cv2.imdecode(img_arr, flags = cv2.IMREAD_COLOR)
        if input_img is None:
            raise ValueError(f"Unable to decode image file: {doc_name}")

        # run voter id ocr
        api_dict, dev_dict = run_voterid_ocr(vid_yolo, ocr, pincode_dict, \
                                             input_img, os.path.basename(doc_name))
        
        list_of_api_dicts.append(api_dict)
        list_of_dev_dicts.append(dev_dict)

    else:
        raise ValueError(f"Unsupported VoterID OCR file type: {doc_name}")



    ### Compile Results ###
    # convert the api dict to dataframe
    final_api_df = pd.DataFrame(list_of_api_dicts)
    final_api_df["REF_NO"] = ref_id

    # for the dev_dict, compile all of them into a single dictionary
    final_dev_dict = {}

    for count, dev_dict in enumerate(list_of_dev_dicts):
        final_dev_dict[f"Image_{count + 1}"] = {}
        final_dev_dict[f"Image_{count + 1}"] = dev_dict



    return final_api_df, final_dev_dict
