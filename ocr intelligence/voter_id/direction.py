"""
Determine Angle/Direction of the fields
"""

import cv2
import pandas as pd
import numpy as np



def check_sublist(ref_list: list, sub_list: list):
    """
    Given two lists, check if list 2/B is a sublist of list 1/A.\n
    For eg., [1, 2, 3, 4, 5] and [2, 3, 5] would return True\n\n
    
    Note! It only checks the order of the intersection

    Parameters
    ----------
    ref_list : list of str
        Reference/Super list of region names

    sub_list : list of str
        Sublist of region names

    Returns
    ----------
    bool
        True/False depending on whether it is a sublist or not
    """
    # get lists of intersecting elements
    inter_1 = [i for i in ref_list if i in sub_list]
    inter_2 = [i for i in sub_list if i in ref_list]


    return inter_1 == inter_2



def get_voter_front_direction(front_df : pd.DataFrame):
    """
    Find direction of front region, depending on the arrangement of the child regions

    Parameters
    ----------
    front_df : pd.DataFrame
        Dataframe containing records of the parent (voter_front) and its child regions

    Returns
    ----------
    direction : {"NA", "Normal", "Upside-Down", "Top-Bottom", "Bottom-Top"}
        String representing the direction of the parent region

    remarks : {"NA", "Using ID in Front; ", "Using Child Regions in Front; "}
        String representing the method used to determine remarks
    """
    # default output values
    direction = "NA"
    remarks = "NA"


    # extract parent record
    parent_df = front_df.loc[front_df["name"] == "voter_front"]
    parent_df = parent_df.reset_index(drop = True)

    # unpack necessary values
    parent_orientation = parent_df["orientation"].values[0]
    parent_x_center = parent_df["x_center"].values[0]
    parent_y_center = parent_df["y_center"].values[0]



    ### 1.) Direction using position of ID ###

    # extract ID record
    id_df = front_df.loc[front_df["name"] == "voter_id"]

    if not id_df.empty:
        id_df = id_df.reset_index(drop = True)
        
        # unpack necessary values
        id_orientation = id_df["orientation"].values[0]
        id_x_center = id_df["x_center"].values[0]
        id_y_center = id_df["y_center"].values[0]


        ## depending on the orientations, get the directions
        if (parent_orientation == id_orientation == "Landscape") and \
           (id_y_center < parent_y_center):
            direction = "Normal"
        
        elif (parent_orientation == id_orientation == "Landscape") and \
             (id_y_center > parent_y_center):
            direction = "Upside-Down"

        elif (parent_orientation == id_orientation == "Portrait") and \
             (id_x_center < parent_x_center):
            direction = "Bottom-Top"
        
        elif (parent_orientation == id_orientation == "Portrait") and \
             (id_x_center > parent_x_center):
            direction = "Top-Bottom"

        elif (parent_orientation == "Portrait") and (id_orientation == "Landscape") and \
             (id_y_center < parent_y_center):
            direction = "Normal"
        
        elif (parent_orientation == "Portrait") and (id_orientation == "Landscape") and \
             (id_y_center > parent_y_center):
            direction = "Upside-Down"
        
        elif (parent_orientation == "Landscape") and (id_orientation == "Portrait") and \
             (id_x_center < parent_x_center):
            direction = "Bottom-Top"

        elif (parent_orientation == "Landscape") and (id_orientation == "Portrait") and \
             (id_x_center > parent_x_center):
            direction = "Top-Bottom"
        

        remarks = "Using ID in Front; "



    ### 2.) Find Direction using Arrangement of Other Child Fields ###
        
    if direction == "NA" or id_df.empty:
        # list of acceptable child fields, and in the specific order
        child_regions = ["voter_name", "voter_father/husband_name", "voter_gender", "voter_dob"]

        # extract the child regions into a separate df
        child_df = front_df.loc[front_df["name"].isin(child_regions)]

        # get maximum orientation
        max_orientation = child_df["orientation"].mode().values[0]

        # get list of region type, x_center, y_center
        list_region_centroids = child_df[["name", "x_center", "y_center"]].values.tolist()


        ## according to the orientation, sort the fields
        ## then, depending on the order, assign the direction
        if (parent_orientation == max_orientation == "Landscape") or \
           (parent_orientation == "Portrait" and parent_orientation != max_orientation):
            # get sorted list of regions, according to y_centroids
            list_region_centroids.sort(key = lambda elem: elem[2], reverse = False)
            arranged_regions = [elem[0] for elem in list_region_centroids]

            # determine direction
            if check_sublist(child_regions, arranged_regions):
                direction = "Normal"
            elif check_sublist(child_regions, arranged_regions[::-1]):
                direction = "Upside-Down"

        
        elif (parent_orientation == max_orientation == "Portrait") or \
             (parent_orientation == "Landscape" and parent_orientation != max_orientation):
            # get sorted list of regions, according to x_centroids
            list_region_centroids.sort(key = lambda elem: elem[1], reverse = False)
            arranged_regions = [elem[0] for elem in list_region_centroids]

            # determine direction
            if check_sublist(child_regions, arranged_regions):
                direction = "Bottom-Top"
            elif check_sublist(child_regions, arranged_regions[::-1]):
                direction = "Top-Bottom"
        

        remarks = "Using Child Regions in Front; "


    return direction, remarks



def get_voter_rear_direction(rear_df : pd.DataFrame):
    """
    Find direction of rear region, depending on the arrangement of the child regions

    Parameters
    ----------
    rear_df : pd.DataFrame
        Dataframe containing records of the parent (voter_rear) and its child regions

    Returns
    ----------
    direction : {"NA", "Normal", "Upside-Down", "Top-Bottom", "Bottom-Top"}
        String representing the direction of the parent region

    remarks : {"NA", "Using Child Regions in Rear; ", "Using DOB in Rear; ",
               "Using Address in Rear; ", "Using Gender in Rear; "}
        String representing the method used to determine remarks
    """
    # default output values
    direction = "NA"
    remarks = "NA"


    # extract parent record and unpack necessary values
    parent_df = rear_df.loc[rear_df["name"] == "voter_rear"]
    parent_df = parent_df.reset_index(drop = True)

    parent_orientation = parent_df["orientation"].values[0]
    parent_x_center = parent_df["x_center"].values[0]
    parent_y_center = parent_df["y_center"].values[0]


    # list of acceptable child fields, and in the specific order
    child_regions = ["voter_gender", "voter_dob", "voter_address", "voter_issuedate"]

    # extract the child regions into a separate df
    child_df = rear_df.loc[rear_df["name"].isin(child_regions)]


    if not child_df.empty:
        child_df = child_df.reset_index(drop = True)


        ### 1.) Direction using position of Gender/DOB/Address ###

        # if there's only 1 child entry and if its any of the three regions
        # then assign direction depending on their positions
        if len(child_df.index) == 1 and child_df["name"].squeeze() in child_regions[0:-1]:
            
            # extract values
            region_name = child_df["name"].squeeze()
            region_orientation = child_df["orientation"].squeeze()
            region_x_center = child_df["x_center"].squeeze()
            region_y_center = child_df["y_center"].squeeze()


            ## depending on the orientations and relative location of child, get the directions
            if (parent_orientation == region_orientation == "Landscape") and \
               (region_y_center < parent_y_center):
                direction = "Normal"
            
            elif (parent_orientation == region_orientation == "Landscape") and \
                 (region_y_center > parent_y_center):
                direction = "Upside-Down"

            elif (parent_orientation == region_orientation == "Portrait") and \
                 (region_x_center < parent_x_center):
                direction = "Bottom-Top"

            elif (parent_orientation == region_orientation == "Portrait") and \
                 (region_x_center > parent_x_center):
                direction = "Top-Bottom"

            elif (parent_orientation == "Portrait") and (region_orientation == "Landscape") and \
                 (region_y_center < parent_y_center):
                direction = "Normal"
            
            elif (parent_orientation == "Portrait") and (region_orientation == "Landscape") and \
                 (region_y_center > parent_y_center):
                direction = "Upside-Down"
            
            elif (parent_orientation == "Landscape") and (region_orientation == "Portrait") and \
                 (region_x_center < parent_x_center):
                direction = "Bottom-Top"

            elif (parent_orientation == "Landscape") and (region_orientation == "Portrait") and \
                 (region_x_center > parent_x_center):
                direction = "Top-Bottom"
            

            # assign the remark string
            if region_name == "voter_gender":
                remarks = "Using Gender in Rear; "
            elif region_name == "voter_dob":
                remarks = "Using DOB in Rear; "
            else:
                remarks = "Using Address in Rear; "
            


        ### 2.) Find Direction using Arrangement of Other Child Fields ###
                
        elif len(child_df.index) > 1:
            # get maximum orientation
            orientation_mode = child_df["orientation"].mode()

            # in some cases, there might be an equal number of orientation values
            # in such cases, use the orientation of the ID region
            if (len(orientation_mode) == 2) and ("voter_id" in rear_df["name"].values):
                # assign ID region's orientation as the max one
                id_row = rear_df.loc[rear_df["name"] == "voter_id"]
                max_orientation = id_row["orientation"].values[0]

            # else, just use the first record of the mode output
            else:
                max_orientation = orientation_mode.values[0]


            # get list of region type, x_center, y_center
            list_region_centroids = child_df[["name", "x_center", "y_center"]].values.tolist()

    
            ## according to the orientation, sort the fields
            ## then, depending on the order, assign the direction
            if (parent_orientation == max_orientation == "Landscape") or \
               (parent_orientation == "Portrait" and parent_orientation != max_orientation):
                # get sorted list of regions, according to y_centroids
                list_region_centroids.sort(key = lambda elem: elem[2], reverse = False)
                arranged_regions = [elem[0] for elem in list_region_centroids]

                # determine direction
                if check_sublist(child_regions, arranged_regions):
                    direction = "Normal"
                elif check_sublist(child_regions, arranged_regions[::-1]):
                    direction = "Upside-Down"

            
            elif (parent_orientation == max_orientation == "Portrait") or \
                 (parent_orientation == "Landscape" and parent_orientation != max_orientation):
                # get sorted list of regions, according to x_centroids
                list_region_centroids.sort(key = lambda elem: elem[1], reverse = False)
                arranged_regions = [elem[0] for elem in list_region_centroids]

                # determine direction
                if check_sublist(child_regions, arranged_regions):
                    direction = "Bottom-Top"
                elif check_sublist(child_regions, arranged_regions[::-1]):
                    direction = "Top-Bottom"
    

            remarks = "Using Child Regions in Rear; "



    return direction, remarks



def find_directions(regions_df: pd.DataFrame):
    """
    Determine direction for the detected fields.\n

    Direction is determined by either of the following:
    1. Position of ID in voter front
    2. Order/Positions of Child regions (Name, Surname, Gender, DOB) in voter front
    3. Position of Gender/DOB/Address in voter rear
    4. Order/Positions of Child regions (Gender, DOB, Address, Issuedate) in voter rear

    Parameters
    ----------
    regions_df : pd.DataFrame
        Yolo output dataframe

    Returns
    ----------
    regions_df : pd.DataFrame
        Modified dataframe with "direction" column added
    """
    final_remarks = ""


    # assign a new direction column to the dataframe
    regions_df["direction"] = "NA"

    # get all unique parent region names
    parent_region_names = regions_df["parent_region_name"].unique()

    # remove "NA" from the list
    parent_region_names = [i for i in parent_region_names if i != "NA"]


    # iterate through the names
    for parent_name in parent_region_names:
        # get the grouped dataframe
        parent_grouped_df = regions_df.loc[(regions_df["region_name"] == parent_name) | \
                                           (regions_df["parent_region_name"] == parent_name)]
        
        if not parent_grouped_df.empty:
            parent_grouped_df = parent_grouped_df.reset_index(drop = True)

            # depending on the type of parent region, determine direction
            if "front" in parent_name:
                direction, remarks = get_voter_front_direction(parent_grouped_df)
            elif "rear" in parent_name:
                direction, remarks = get_voter_rear_direction(parent_grouped_df)
            

            # assign the outputs
            regions_df.loc[regions_df["region_name"] == parent_name, "direction"] = direction
            regions_df.loc[regions_df["parent_region_name"] == parent_name, "direction"] = direction
            final_remarks += remarks


    ## clean up the final remarks
    final_remarks = final_remarks.replace("NA", "")

    if final_remarks.endswith("; "):
        final_remarks = final_remarks[0 : -2]

    if final_remarks == "":
        final_remarks = "NA"



    return regions_df, final_remarks
