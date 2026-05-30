"""
Detect VoterID fields, filter them, find orientation, find parent region
"""

# Turn off SSL Verification
import ssl
ssl._create_default_https_context = ssl._create_unverified_context


import pandas as pd
import numpy as np
import torch
import torchvision
import cv2





def get_filtered_regions(df : pd.core.frame.DataFrame):
    """
    Given the yolo results, return only the regions with highest confidence

    Parameters
    ----------
    df : pd.core.frame.DataFrame
        Input dataframe, results predicted by Yolo

    Returns
    ----------
    filtered_df : pd.core.frame.DataFrame
        filtered dataframe
    """
    # sort the dataframe by confidence value, in descending order
    sorted_df = df.sort_values(by = ["confidence"], ascending = False)
    sorted_df = sorted_df.reset_index(drop = True)

    # remove the duplicate regions, but keeping only the first entry (the one with the highest confidence)
    filtered_df = sorted_df.drop_duplicates(subset = ["name"], keep = "first")
    filtered_df = filtered_df.reset_index(drop = True)


    return filtered_df



def get_centroids(xmin: float, ymin: float, xmax: float, ymax: float):
    """
    Function to calculate the centroid of the bounding box

    Parameters
    ----------
    xmin, ymin, xmax, ymax : float
        X- and Y-axis coordinates of the bounding box

    Returns
    ----------
    x_center, y_center : float
        X- and Y-axis centroids of the bounding box
    """
    # calculate the x-axis centroid
    x_center = (xmax + xmin) / 2

    # calculate the y-axis centroid
    y_center = (ymax + ymin) / 2

    return x_center, y_center



def get_bbox_orientation(label: str, xmin: float, ymin: float, xmax: float, ymax: float):
    """
    Function to get orientation (landscape/portrait) of the detected regions

    Parameters
    ----------
    label : str
        Label of the bounding box
    
    xmin, ymin, xmax, ymax : float
        Coordinates of the detected bounding box

    Returns
    ----------
    orient : {"NA", "Landscape", "Portrait"}
        String representing the orientation of the bounding box
        Except for voter_photo (returns "NA")
    """
    # output orientation
    orient = "NA"

    # ignore the parent and photo regions
    if label == "voter_photo":
        orient = "NA"
    
    else:
        # if the horizontal distance is greater than the vertical, it's landscape
        # else, it's portrait 
        if abs(xmax - xmin) >= abs(ymax - ymin):
            orient = "Landscape"
        else:
            orient = "Portrait"


    # return the output
    return orient



def assign_names_to_regions(df: pd.DataFrame):
    """
    Add region names to the records (like "front_0", "name_0", ...)

    Parameters
    ----------
    df : pd.DataFrame
        Input dataframe

    Returns
    ----------
    df : pd.DataFrame
        Dataframe with region name added
    """
    # dictionary of yolo region type as key, and new name + count as value
    region_names_dict = {"voter_dob": ["dob", 0], "voter_id": ["id", 0],
                         "voter_gender": ["gender", 0], "voter_rear": ["rear", 0],
                         "voter_front": ["front", 0], "voter_address": ["address", 0],
                         "voter_father/husband_name": ["surname", 0],
                         "voter_photo": ["photo", 0], "voter_name": ["name", 0],
                         "voter_issuedate": ["issuedate", 0]}
    

    # add a region name column with default values
    df["region_name"] = "NA"

    # reset index
    df = df.reset_index(drop = True)


    # iterate through the dataframe to assign the region names
    for row in df.itertuples():
        # region name
        region_name = f"{region_names_dict[row.name][0]}_{region_names_dict[row.name][1]}"

        # assign the name to the corresponding row in the dataframe
        df.at[row.Index, "region_name"] = region_name

        # update the count in the dictionary
        region_names_dict[row.name][1] += 1

    
    return df



def get_max_iou_region(bbox_name: str, bbox_coords: list, parent_df: pd.DataFrame):
    """
    Find parent region for the provided bounding box coordinates

    Parameters
    ----------
    bbox_name : str
        Name/Type of the bounding box

    bbox_coords : list of float
        [xmin, ymin, xmax, ymax] coordinates of the input bounding box

    parent_df : pd.DataFrame
        Yolo Dateframe containing only the parent regions (voter_front, voter_rear)
    
    Returns
    ----------
    parent_region_name : str
        Name of parent region with which the bounding box has highest overlap (IoU)
        If no overlap, "NA" is returned
    """
    # default values
    max_iou = -1
    parent_region_name = "NA"


    # skip the parent regions. only work with child regions
    if bbox_name not in ["voter_front", "voter_rear"]:
        
        # convert the input coordinate list into a tensor
        bbox_coord_tensor = torch.tensor([bbox_coords], dtype = torch.float32)


        # iterate through all the parent regions to find highest overlap
        for row in parent_df.itertuples(index = False):
            # pack the parent region coordinates into a list
            parent_coords = [row.xmin, row.ymin, row.xmax, row.ymax]

            # convert to tensor
            parent_coord_tensor = torch.tensor([parent_coords], dtype = torch.float32)


            # calculate IoU
            iou = torchvision.ops.boxes.box_iou(bbox_coord_tensor, parent_coord_tensor)
            iou = iou.item()


            # if no overlap, skip
            if iou == 0:
                continue
            else:
                if iou < max_iou:
                    continue
                # if iou is higher, store the parent name
                else:
                    max_iou = iou
                    parent_region_name = row.region_name


    return parent_region_name



def find_parent_regions(regions_df: pd.DataFrame):
    """
    Find and assign parent names to the child regions(id, photo, address, etc.)

    Parameters
    ----------
    regions_df : pd.DataFrame
        Yolov5 Dataframe

    Returns
    ----------
    regions_df : pd.DataFrame
        Yolov5 Dataframe, with parent_name column\n
        If no parent found, "NA"\n
        "NA" is also filled for the voter_front/_rear rows
    """
    # add a parent column with default values
    regions_df["parent_region_name"] = "NA"


    # get the parent regions as a separate dataframe
    parent_df = regions_df.loc[(regions_df["name"] == "voter_front") | (regions_df["name"] == "voter_rear")]


    # assign the parent names using the function 
    if not parent_df.empty:
        # reset index of parent df
        parent_df = parent_df.reset_index(drop = True)

        # run function to get parent_name
        regions_df["parent_region_name"] = regions_df.apply(lambda row: get_max_iou_region(row["name"],
                                                                                           [row["xmin"], \
                                                                                            row["ymin"], \
                                                                                            row["xmax"], \
                                                                                            row["ymax"]],
                                                                                           parent_df),
                                                            axis = 1)


    return regions_df



def detect_voterid_regions(img: np.ndarray, voterid_yolo):
    """
    Run Yolov5 inference on the provided image

    Parameters
    ----------
    img : np.ndarray
        Input BGR image

    voterid_yolo
        Yolov5 model for VoterID

    Returns
    ----------
    results_df : pd.DataFrame
        Output dataframe
    """
    # run yolov5 inference on RGB image
    results = voterid_yolo(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))

    # convert the output to pandas dataframe
    results_df = results.pandas().xyxy[0]


    if not results_df.empty:
        # filter duplicate regions by confidence
        results_df = get_filtered_regions(results_df)

        # get centroids for all detected regions
        results_df[["x_center", "y_center"]] = results_df.apply(lambda row: get_centroids(row["xmin"], row["ymin"],
                                                                                          row["xmax"], row["ymax"]),
                                                                axis = 1,
                                                                result_type = "expand")

        # get orientation for the regions
        results_df["orientation"] = results_df.apply(lambda row: get_bbox_orientation(row["name"], row["xmin"],
                                                                                      row["ymin"], row["xmax"],
                                                                                      row["ymax"]),
                                                     axis = 1)
        
        # assign names to each of the regions
        results_df = assign_names_to_regions(results_df)

        # assign the parent regions to the child regions
        results_df = find_parent_regions(results_df)


        ## TODO: filter duplicate regions within parent groups, rather than entire df at once


        ## finally, remove the records where the fields have no parent
        # check if there are any parent records in the df
        if any(results_df["name"].isin(["voter_front", "voter_rear"])):
            # if so, remove fields where parent is "NA"
            results_df = results_df.loc[(results_df["name"] == "voter_front") | \
                                        (results_df["name"] == "voter_rear") | \
                                        (results_df["parent_region_name"] != "NA")]
            
            # reset index
            results_df = results_df.reset_index(drop = True)
            

    return results_df
