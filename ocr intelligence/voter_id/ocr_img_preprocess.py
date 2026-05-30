"""
Image Pre-Processing for OCR, and PaddleOCR Inference
"""

import cv2
import pandas as pd
import numpy as np



def rotate_coords_by_90_degrees(bbox: list, rot_width: int):
    """
    Function to calculate new coordinates after rotation by 90 degrees clockwise  

    [https://stackoverflow.com/questions/71960632/how-to-rotate-a-rectangle-bounding-box-together-with-an-image]

    Parameters
    ----------
    bbox : list of float
        [xmin, ymin, xmax, ymax]

    rot_width : int
        Width of image after rotation of 90 degrees clockwise

    Returns
    ----------
    new_xmin, new_ymin, new_xmax, new_ymax : float
        New coordinates
    """
    # unpack original coordinates
    xmin, ymin, xmax, ymax = bbox

    # rotate the coordinates to the 90 degrees
    new_xmin = rot_width - ymax
    new_ymin = xmin

    new_xmax = rot_width - ymin
    new_ymax = xmax

    return new_xmin, new_ymin, new_xmax, new_ymax



def get_rotated_img_and_coords(img: np.ndarray, coord_df: pd.DataFrame, direction: str):
    """
    Function to correct the image according to the provided direction, and correct the coordinates

    Parameters
    ----------
    img : np.ndarray
        Image to be rotated
    
    coord_df : pd.DataFrame
        Coordinates of the child regions in the original image

    direction : {"NA", "Normal", "Upside-Down", "Bottom-Top", "Top-Bottom"}
        Direction of the image

    Returns
    ----------
    img : np.ndarray
        Rotated image

    coord_dict : dict
        Dictionary of the bounding box coordinates corresponding to the rotated image
         Key = region name  
         Val = [xmin, ymin, xmax, ymax]
    """
    # dictionary to store the coordinates
    coord_dict = {}

    # get original image's dimensions
    height, width, _ = img.shape


    # depending on the direction, get the angle and rotated image
    if direction == "Upside-Down":
        angle = 180
        img = cv2.rotate(img, cv2.ROTATE_180)

    elif direction == "Bottom-Top":
        angle = 90
        img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
    
    elif direction == "Top-Bottom":
        angle = 270
        img = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
    
    else:
        angle = 0


    # iterate through the rows to calculate the new coordinates
    for row in coord_df.itertuples(index = False):
        # get the original coordinates
        xmin = row.xmin
        ymin = row.ymin
        xmax = row.xmax
        ymax = row.ymax
        region_name = row.region_name


        # according to the angle, invoke the rotated coords calculation function
        if angle == 90:
            xmin, ymin, xmax, ymax = rotate_coords_by_90_degrees([xmin, ymin, xmax, ymax], height)
        elif angle == 180:
            xmin, ymin, xmax, ymax = rotate_coords_by_90_degrees([xmin, ymin, xmax, ymax], height)
            xmin, ymin, xmax, ymax = rotate_coords_by_90_degrees([xmin, ymin, xmax, ymax], width)
        elif angle == 270:
            xmin, ymin, xmax, ymax = rotate_coords_by_90_degrees([xmin, ymin, xmax, ymax], height)
            xmin, ymin, xmax, ymax = rotate_coords_by_90_degrees([xmin, ymin, xmax, ymax], width)
            xmin, ymin, xmax, ymax = rotate_coords_by_90_degrees([xmin, ymin, xmax, ymax], height)


        # add to the dictionary
        coord_dict[region_name] = [xmin, ymin, xmax, ymax]


    return img, coord_dict



def stack_img_for_ocr(img_coord_list: list):
    """
    Function to generate image for OCR by stacking the regions for detection

    Parameters
    ----------
    img_coord_list : list of list of np.ndarray and dictionary
        [Input BGR image array, dictionary of coordinates]

    Returns
    ----------
    ocr_img : np.ndarray
        Image to be used for OCR

    new_coord_dict : dict
        Dictionary of new region coordinates that correspond to the ocr_img
         key = region name
         value = [xmin, ymin, xmax, ymax]
    """
    # output dictionary
    new_coord_dict = {}


    ## calculate final ocr image dimension
    final_height, final_width = [], []

    for img, _ in img_coord_list:
        # get image dimension
        height, width, _ = img.shape

        # add to list
        final_height.append(height)
        final_width.append(50 + width + 50)

    # the images will be stacked horizontally
    # with atleast 50 px buffers between the images, and the edges
    final_height = max(final_height) + 100
    final_width = sum(final_width)


    ## create empty array for the ocr image
    ocr_img = np.zeros((final_height, final_width, 3), dtype = np.uint8)

    # initial starting coordinates for the parent regions
    start_parent_xmin, start_parent_ymin = 50, 50
    start_parent_xmax, start_parent_ymax = 0, 0


    ## add the images to ocr_img
    for region_img, region_coord_dict in img_coord_list:
        # get cropped ID dimension
        height, width,_ = region_img.shape

        # set ending coordinates for the parent region
        start_parent_xmax = start_parent_xmin + width
        start_parent_ymax = start_parent_ymin + height

        # copy the image
        ocr_img[int(start_parent_ymin) : int(start_parent_ymax),
                int(start_parent_xmin) : int(start_parent_xmax)] = region_img

        # add the coordinates for this region in ocr_img to dictionary
        for region_name, coords in region_coord_dict.items():
            # unpack the coordinates
            xmin, ymin, xmax, ymax = coords

            # modify the coordinates to correspond to the new image
            ymin += start_parent_ymin
            ymax += start_parent_ymin
            xmin += start_parent_xmin
            xmax += start_parent_xmin

            # add to the dictionary
            new_coord_dict[region_name] = [xmin, ymin, xmax, ymax]


        # update the coordinate for the next image
        start_parent_xmin = start_parent_xmax + 50
    

    return ocr_img, new_coord_dict



def get_ocr_img(img: np.ndarray, voter_df : pd.DataFrame):
    """
    Function to calculate new coordinates with buffers, and generate image for ocr

    Parameters
    ----------
    img : np.ndarray
        Input BGR image

    voter_df : pd.DataFrame
        Yolo dataframe

    Returns
    ----------
    ocr_img : np.ndarray
        Image for OCR inference

    region_coords : dict
        Dictionary where key = name of region; value = list of coordinates in ocr_img
    """
    # outputs
    ocr_img = None
    region_coords = None

    # get image dimension
    height, width, _ = img.shape

    # list to store cropped and rotated images and its coordinates
    imgs_coords_list = []


    # group the dataframes according to the parent and child regions
    front_df = voter_df.loc[voter_df["name"] == "voter_front"]
    rear_df = voter_df.loc[voter_df["name"] == "voter_rear"]
    front_child_df = voter_df.loc[voter_df["parent_region_name"].str.contains("front_") == True]
    rear_child_df = voter_df.loc[voter_df["parent_region_name"].str.contains("rear_") == True]



    # crop the front region, and correct its direction
    if not front_df.empty and not front_child_df.empty:
        # reset indexes
        front_df = front_df.reset_index(drop = True)
        front_child_df = front_child_df.reset_index(drop = True)

        # unpack the parent values (add a buffer of 10 px if possible)
        parent_xmin = max(front_df["xmin"].values[0] - 10, 0)
        parent_ymin = max(front_df["ymin"].values[0] - 10, 0)
        parent_xmax = min(front_df["xmax"].values[0] + 10, width)
        parent_ymax = min(front_df["ymax"].values[0] + 10, height)
        parent_direction = front_df["direction"].values[0]

        # crop the image to the parent region
        front_voter_img = img[int(parent_ymin) : int(parent_ymax), \
                              int(parent_xmin) : int(parent_xmax)]

        # modify the child region coordinates to fit into the cropped image
        front_child_df["xmin"] = front_child_df["xmin"] - parent_xmin
        front_child_df["xmax"] = front_child_df["xmax"] - parent_xmin
        front_child_df["ymin"] = front_child_df["ymin"] - parent_ymin
        front_child_df["ymax"] = front_child_df["ymax"] - parent_ymin


        # get the rotated image and coordinates
        rot_img, coord_dict = get_rotated_img_and_coords(front_voter_img, front_child_df, parent_direction)

        # add to the list
        imgs_coords_list.append([rot_img, coord_dict])


    # crop the rear region, and correct its direction
    if not rear_df.empty and not rear_child_df.empty:
        # reset indexes
        rear_df = rear_df.reset_index(drop = True)
        rear_child_df = rear_child_df.reset_index(drop = True)

        # unpack the parent values (add a buffer of 10 px if possible)
        parent_xmin = max(rear_df["xmin"].values[0] - 10, 0)
        parent_ymin = max(rear_df["ymin"].values[0] - 10, 0)
        parent_xmax = min(rear_df["xmax"].values[0] + 10, width)
        parent_ymax = min(rear_df["ymax"].values[0] + 10, height)
        parent_direction = rear_df["direction"].values[0]

        # crop the image to the parent region
        rear_voter_img = img[int(parent_ymin) : int(parent_ymax), \
                             int(parent_xmin) : int(parent_xmax)]

        # modify the child region coordinates to fit into the cropped image
        rear_child_df["xmin"] = rear_child_df["xmin"] - parent_xmin
        rear_child_df["xmax"] = rear_child_df["xmax"] - parent_xmin
        rear_child_df["ymin"] = rear_child_df["ymin"] - parent_ymin
        rear_child_df["ymax"] = rear_child_df["ymax"] - parent_ymin


        # get the rotated image and coordinates
        rot_img, coord_dict = get_rotated_img_and_coords(rear_voter_img, rear_child_df, parent_direction)

        # add to the list
        imgs_coords_list.append([rot_img, coord_dict])



    ## horizontally stack the images
    if imgs_coords_list:
        ocr_img, region_coords = stack_img_for_ocr(imgs_coords_list)


    return ocr_img, region_coords
