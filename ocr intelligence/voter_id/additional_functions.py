import pandas as pd
import os
import base64
import cv2
import numpy as np
from pdf2image import convert_from_bytes



def get_imgs_from_pdf(pdf_b64_str: str, pdf_filename: str):
    """
    Function to convert all pages in an input pdf file to a list of opencv image arrays

    Parameters
    ----------
    pdf_b64_str : str
        PDF file as the b64 encoded string

    pdf_filename : str
        PDF file's basename

    Returns
    ----------
    list_of_images : list of tuples
        List of tuple containing image name and opencv image arrays
    """
    # list to store images of all pages in pdf file
    list_of_images = []

    # get basename of pdf file
    basename = os.path.basename(pdf_filename)
    filename, _ = os.path.splitext(basename)
    filename += "_pdf_page"


    # convert base64 string to bytes
    pdf_data = pdf_b64_str.encode('ascii')
    content = base64.b64decode(pdf_data)

    # get PIL images from the pdf
    pdf_pages = convert_from_bytes(content)


    # for all the pages, convert to bgr image arrays, and add to list
    for idx, page in enumerate(pdf_pages):
        # convert to bgr array
        img_array = np.array(page)
        bgr_img = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

        # get name for this image
        img_name = f"{filename}_{idx}.jpg"

        # append to list
        list_of_images.append((img_name, bgr_img))
    

    return list_of_images



def get_output_dictionaries(filename: str, det_df: pd.DataFrame, dir_remarks: str, \
                            ocr_dict: dict, text_dict: dict):
    """
    Function to compile all results and return two dictionaries

    Parameters
    ----------
    filename : str
        Input file's name

    det_df : pd.DataFrame
        Dataframe containing filtered voter id region details

    dir_remarks : str
        String indicating how the direction was determined

    ocr_dict : dict
        Dictionary containing the OCR prediction and confidence
    
    text_dict : dict
        Dictionary containing the cleaned results for each field
    """
    # output for development dictionary
    dev_dict = {}
    dev_dict["filename"] = filename
    dev_dict["processing_time"] = 0.0
    dev_dict["direction_remarks"] = dir_remarks
    
    dev_dict["voter_front"] = {}
    dev_dict["voter_front"]["region_name"] = "NA"
    dev_dict["voter_front"]["parent_name"] = "NA"
    dev_dict["voter_front"]["direction"] = "NA"
    dev_dict["voter_front"]["yolo_xmin"] = -1
    dev_dict["voter_front"]["yolo_ymin"] = -1
    dev_dict["voter_front"]["yolo_xmax"] = -1
    dev_dict["voter_front"]["yolo_ymax"] = -1
    dev_dict["voter_front"]["yolo_conf"] = 0.0

    dev_dict["voter_rear"] = {}
    dev_dict["voter_rear"]["region_name"] = "NA"
    dev_dict["voter_rear"]["parent_name"] = "NA"
    dev_dict["voter_rear"]["direction"] = "NA"
    dev_dict["voter_rear"]["yolo_xmin"] = -1
    dev_dict["voter_rear"]["yolo_ymin"] = -1
    dev_dict["voter_rear"]["yolo_xmax"] = -1
    dev_dict["voter_rear"]["yolo_ymax"] = -1
    dev_dict["voter_rear"]["yolo_conf"] = 0.0

    dev_dict["voter_id"] = {}
    dev_dict["voter_id"]["region_name"] = "NA"
    dev_dict["voter_id"]["parent_name"] = "NA"
    dev_dict["voter_id"]["direction"] = "NA"
    dev_dict["voter_id"]["yolo_xmin"] = -1
    dev_dict["voter_id"]["yolo_ymin"] = -1
    dev_dict["voter_id"]["yolo_xmax"] = -1
    dev_dict["voter_id"]["yolo_ymax"] = -1
    dev_dict["voter_id"]["yolo_conf"] = 0.0
    dev_dict["voter_id"]["ocr_id"] = "NA"
    dev_dict["voter_id"]["ocr_conf"] = 0.0

    dev_dict["voter_name"] = {}
    dev_dict["voter_name"]["region_name"] = "NA"
    dev_dict["voter_name"]["parent_name"] = "NA"
    dev_dict["voter_name"]["direction"] = "NA"
    dev_dict["voter_name"]["yolo_xmin"] = -1
    dev_dict["voter_name"]["yolo_ymin"] = -1
    dev_dict["voter_name"]["yolo_xmax"] = -1
    dev_dict["voter_name"]["yolo_ymax"] = -1
    dev_dict["voter_name"]["yolo_conf"] = 0.0
    dev_dict["voter_name"]["ocr_name"] = "NA"
    dev_dict["voter_name"]["ocr_conf"] = 0.0

    dev_dict["voter_surname"] = {}
    dev_dict["voter_surname"]["region_name"] = "NA"
    dev_dict["voter_surname"]["parent_name"] = "NA"
    dev_dict["voter_surname"]["direction"] = "NA"
    dev_dict["voter_surname"]["yolo_xmin"] = -1
    dev_dict["voter_surname"]["yolo_ymin"] = -1
    dev_dict["voter_surname"]["yolo_xmax"] = -1
    dev_dict["voter_surname"]["yolo_ymax"] = -1
    dev_dict["voter_surname"]["yolo_conf"] = 0.0
    dev_dict["voter_surname"]["ocr_surname"] = "NA"
    dev_dict["voter_surname"]["ocr_relation"] = "NA"
    dev_dict["voter_surname"]["ocr_conf"] = 0.0

    dev_dict["voter_gender"] = {}
    dev_dict["voter_gender"]["region_name"] = "NA"
    dev_dict["voter_gender"]["parent_name"] = "NA"
    dev_dict["voter_gender"]["direction"] = "NA"
    dev_dict["voter_gender"]["yolo_xmin"] = -1
    dev_dict["voter_gender"]["yolo_ymin"] = -1
    dev_dict["voter_gender"]["yolo_xmax"] = -1
    dev_dict["voter_gender"]["yolo_ymax"] = -1
    dev_dict["voter_gender"]["yolo_conf"] = 0.0
    dev_dict["voter_gender"]["ocr_gender"] = "NA"
    dev_dict["voter_gender"]["ocr_conf"] = 0.0

    dev_dict["voter_dob"] = {}
    dev_dict["voter_dob"]["region_name"] = "NA"
    dev_dict["voter_dob"]["parent_name"] = "NA"
    dev_dict["voter_dob"]["direction"] = "NA"
    dev_dict["voter_dob"]["yolo_xmin"] = -1
    dev_dict["voter_dob"]["yolo_ymin"] = -1
    dev_dict["voter_dob"]["yolo_xmax"] = -1
    dev_dict["voter_dob"]["yolo_ymax"] = -1
    dev_dict["voter_dob"]["yolo_conf"] = 0.0
    dev_dict["voter_dob"]["ocr_dob"] = "NA"
    dev_dict["voter_dob"]["ocr_age_scanned"] = "NA"
    dev_dict["voter_dob"]["ocr_age_date"] = "NA"
    dev_dict["voter_dob"]["ocr_conf"] = 0.0

    dev_dict["voter_address"] = {}
    dev_dict["voter_address"]["region_name"] = "NA"
    dev_dict["voter_address"]["parent_name"] = "NA"
    dev_dict["voter_address"]["direction"] = "NA"
    dev_dict["voter_address"]["yolo_xmin"] = -1
    dev_dict["voter_address"]["yolo_ymin"] = -1
    dev_dict["voter_address"]["yolo_xmax"] = -1
    dev_dict["voter_address"]["yolo_ymax"] = -1
    dev_dict["voter_address"]["yolo_conf"] = 0.0
    dev_dict["voter_address"]["ocr_address"] = "NA"
    dev_dict["voter_address"]["ocr_houseno"] = "NA"
    dev_dict["voter_address"]["ocr_pincode"] = "NA"
    dev_dict["voter_address"]["ocr_district"] = "NA"
    dev_dict["voter_address"]["ocr_street"] = "NA"
    dev_dict["voter_address"]["ocr_conf"] = 0.0

    dev_dict["voter_issuedate"] = {}
    dev_dict["voter_issuedate"]["region_name"] = "NA"
    dev_dict["voter_issuedate"]["parent_name"] = "NA"
    dev_dict["voter_issuedate"]["direction"] = "NA"
    dev_dict["voter_issuedate"]["yolo_xmin"] = -1
    dev_dict["voter_issuedate"]["yolo_ymin"] = -1
    dev_dict["voter_issuedate"]["yolo_xmax"] = -1
    dev_dict["voter_issuedate"]["yolo_ymax"] = -1
    dev_dict["voter_issuedate"]["yolo_conf"] = 0.0
    dev_dict["voter_issuedate"]["ocr_issuedate"] = "NA"
    dev_dict["voter_issuedate"]["ocr_conf"] = 0.0



    if ocr_dict and text_dict and not det_df.empty:
        # store the results
        for row in det_df.itertuples(index = False):
            # get the type of field
            if row.name == "voter_father/husband_name":
                key = "voter_surname"
            elif row.name in ["NA", "voter_photo"]:
                key = "NA"
            else:
                key = row.name


            # store the values
            if key != "NA":
                dev_dict[key]["region_name"] = row.region_name
                dev_dict[key]["parent_name"] = row.parent_region_name
                dev_dict[key]["direction"] = row.direction
                dev_dict[key]["yolo_xmin"] = row.xmin
                dev_dict[key]["yolo_ymin"] = row.ymin
                dev_dict[key]["yolo_xmax"] = row.xmax
                dev_dict[key]["yolo_ymax"] = row.ymax
                dev_dict[key]["yolo_conf"] = row.confidence

                if key not in ["voter_front", "voter_rear"]:
                    dev_dict[key]["ocr_conf"] = ocr_dict[row.region_name][1]

                if key == "voter_id":
                    dev_dict[key]["ocr_id"] = text_dict["id"]
                elif key == "voter_name":
                    dev_dict[key]["ocr_name"] = text_dict["name"]
                elif key == "voter_surname":
                    dev_dict[key]["ocr_surname"] = text_dict["surname"]
                    dev_dict[key]["ocr_relation"] = text_dict["relation"]
                elif key == "voter_gender":
                    dev_dict[key]["ocr_gender"] = text_dict["gender"]
                elif key == "voter_dob":
                    dev_dict[key]["ocr_dob"] = text_dict["dob"]
                    dev_dict[key]["ocr_age_scanned"] = text_dict["age_scanned"]
                    dev_dict[key]["ocr_age_date"] = text_dict["age_date"]
                elif key == "voter_address":
                    dev_dict[key]["ocr_address"] = text_dict["address"]
                    dev_dict[key]["ocr_houseno"] = text_dict["house_number"]
                    dev_dict[key]["ocr_pincode"] = text_dict["pincode"]
                    dev_dict[key]["ocr_district"] = text_dict["district"]
                    dev_dict[key]["ocr_street"] = text_dict["street_address"]
                elif key == "voter_issuedate":
                    dev_dict[key]["ocr_issuedate"] = text_dict["issuedate"]



    # output for API
    output_dict = {}
    output_dict["REF_NO"] = "NA"
    output_dict["FILENAME"] = filename
    output_dict["PROCESS_TIME"] = 0.0
    output_dict["API_START_TIME"] = "NA"
    output_dict["API_END_TIME"] = "NA"
    output_dict["ID"] = dev_dict["voter_id"]["ocr_id"]
    output_dict["ID_OCR_CONF"] = dev_dict["voter_id"]["ocr_conf"]
    output_dict["ID_YOLO_CONF"] = dev_dict["voter_id"]["yolo_conf"]
    output_dict["NAME"] = dev_dict["voter_name"]["ocr_name"]
    output_dict["NAME_OCR_CONF"] = dev_dict["voter_name"]["ocr_conf"]
    output_dict["NAME_YOLO_CONF"] = dev_dict["voter_name"]["yolo_conf"]
    output_dict["RELATION_NAME"] = dev_dict["voter_surname"]["ocr_surname"]
    output_dict["RELATION_TYPE"] = dev_dict["voter_surname"]["ocr_relation"]
    output_dict["RELATION_OCR_CONF"] = dev_dict["voter_surname"]["ocr_conf"]
    output_dict["RELATION_YOLO_CONF"] = dev_dict["voter_surname"]["yolo_conf"]
    output_dict["GENDER"] = dev_dict["voter_gender"]["ocr_gender"]
    output_dict["GENDER_OCR_CONF"] = dev_dict["voter_gender"]["ocr_conf"]
    output_dict["GENDER_YOLO_CONF"] = dev_dict["voter_gender"]["yolo_conf"]
    output_dict["DOB"] = dev_dict["voter_dob"]["ocr_dob"]
    output_dict["AGE_SCAN"] = dev_dict["voter_dob"]["ocr_age_scanned"]
    output_dict["AGE_DATE"] = dev_dict["voter_dob"]["ocr_age_date"]
    output_dict["DOB_OCR_CONF"] = dev_dict["voter_dob"]["ocr_conf"]
    output_dict["DOB_YOLO_CONF"] = dev_dict["voter_dob"]["yolo_conf"]
    output_dict["ADDRESS"] = dev_dict["voter_address"]["ocr_address"]
    output_dict["HOUSE_NO"] = dev_dict["voter_address"]["ocr_houseno"]
    output_dict["PINCODE"] = dev_dict["voter_address"]["ocr_pincode"]
    output_dict["STREET_ADDRESS"] = dev_dict["voter_address"]["ocr_street"]
    output_dict["DISTRICT"] = dev_dict["voter_address"]["ocr_district"]
    output_dict["ADDRESS_OCR_CONF"] = dev_dict["voter_address"]["ocr_conf"]
    output_dict["ADDRESS_YOLO_CONF"] = dev_dict["voter_address"]["yolo_conf"]
    output_dict["ISSUEDATE"] = dev_dict["voter_issuedate"]["ocr_issuedate"]
    output_dict["ISSUEDATE_OCR_CONF"] = dev_dict["voter_issuedate"]["ocr_conf"]
    output_dict["ISSUEDATE_YOLO_CONF"] = dev_dict["voter_issuedate"]["yolo_conf"]



    return output_dict, dev_dict
