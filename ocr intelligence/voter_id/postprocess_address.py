from .postprocess_helper_functions import check_subsequence
from .postprocess_helper_functions import get_word_distances
from .postprocess_helper_functions import find_best_match_str_window
from .postprocess_helper_functions import correct_spacing_in_string
from .postprocess_helper_functions import get_matching_scores_for_str

import re
import numpy as np
import copy
import jellyfish
import indiapins



def remove_address_keyword(addr_list : list):
    """
    Due to Yolov5 and PaddleOCR bounding box outputs, the "address" keyword gets included (sometimes)
    in the address string. However, it won't always be accurate. So, have to look for similar words

    Parameters
    ----------
    addr_list : list of str
        Input address list, that was split line-wise

    Returns
    ----------
    mod_addr_list : list of str
        "Address" keywords remove from the string (any position) in the list
    """
    # default output list
    mod_addr_list = []

    # list of "address"-similar words (curated from multiple ocr runs)
    addr_word_list = ["addresso.", "addressr", "address", "addrgss", \
                      "a.dress", "adaress", "adcrass", "audress", \
                      "gidress", "dress", "addres", "aodress", \
                      "addrss", "addrec", "addrees", "addreee", "addre"]


    for addr_line in addr_list:
        # first, check if any strings from the curated list is present
        match_found = False
        
        # if any of these words exactly match, replace that
        for word in addr_word_list:
            if word in addr_line.lower():
                # use index to remove the keyword
                start_idx = addr_line.lower().find(word)
                addr_line = addr_line[0 : start_idx] + addr_line[(start_idx + len(word)) : ]

                addr_line = addr_line.strip()

                match_found = True
                break

        
        # if a match was not found, try using the similarity search
        if not match_found:
            # find scores for each word in the input address
            sim_word_scores = get_word_distances(addr_line, "Address")

            # remove the first "Address"-similar word only if the scores are good
            for [word, ratio, dist] in sim_word_scores:
                if ratio >= 0.36 and dist <= 5:
                    # in case there is special characters '#' or '-' or '/' in the string,
                    # replace the substring until that point
                    if any(x in word for x in ["#", "/", "-"]):
                        word = re.split("[#/-]", word)[0]
                        
                    addr_line = addr_line.replace(word, "")
                    addr_line = addr_line.strip()

                    break
                
                else:
                    continue
        

        # update the string in the list
        mod_addr_list.append(addr_line)
    
    return mod_addr_list



def get_house_number(addr_list : list):
    """
    Function to extract house number from the address string

    Parameters
    ----------
    addr_list : list of str
        Input address list, that was split line-wise
    
    Returns
    ----------
    house : str
        Extracted house number. If no detection, "NA" is returned
    """
    # default output string
    house = "NA"


    ###--- 1) Find String That Likely Contains House Number ---###
    house_num_str = ""


    # check if the first line has house number
    if re.search(r'\d', addr_list[0]):
        house_num_str = addr_list[0]

        # if only 1 line, use the first half of the string
        if len(addr_list) <= 1:
            house_num_str = house_num_str[0 : len(house_num_str) // 2 - 2]
        
        house_num_str = house_num_str.replace(":", "", 1).strip()



        ## remove large words following the house number (> 3)

        # get list of digit sequence
        num_seq = re.findall(r'\d+', house_num_str)

        if not num_seq:
            house_num_str = "NA"
        
        else:
            # ignore if the last sequence is too large
            if len(num_seq[-1]) < 6:
                # get the ending index of the last digit sequence
                last_idx = house_num_str.rfind(num_seq[-1]) + len(str(num_seq[-1]))

                # consider the string after the last digits
                tmp_str = house_num_str[last_idx : ]

                if " " in tmp_str or "," in tmp_str:
                    # split words by space or ",", and remove ones with length >= 3
                    tmp_str_list = re.split("[, ]", tmp_str)
                    tmp_str_list = [elem if len("".join(re.findall(r"[a-zA-Z]", elem))) < 3 \
                                    else "" for elem in tmp_str_list]

                    # if first element is empty, just use the string up until the index
                    if tmp_str_list[0] == "":
                        house_num_str = house_num_str[0 : last_idx]
                    
                    else:
                        # otherwise, add the words to house string until a "" is encountered
                        idx = 0

                        while tmp_str_list[idx] != "":
                            house_num_str += f" {tmp_str_list[idx]}"
                            idx += 1


    else:
        # if first line does not contain digits, consider the subsequent element
        # Note: in a 2-line address list, if first line does not have numbers,
        # 2nd line would more likely contain pincode

        if len(addr_list) > 2:
            # if there's only 2/3 lines, use half of the first element
            if len(addr_list) // 2 == 1:
                half_length = len(addr_list[1]) // 2
                house_num_str = addr_list[1][0 : half_length]
                house_num_str = house_num_str.replace(":", "").strip()
            
            # else, just use the second line
            else:
                house_num_str = addr_list[1].replace(":", "").strip()

        else:
            house_num_str = "NA"



    ###--- 2) Determine House Number ---###

    # if length is too small, and assuming address is correctly removed, use this string as house number
    if len(house_num_str) <= 13 and re.search(r'\d', house_num_str):
        house = house_num_str.strip()


    elif house_num_str != "NA":
        # otherwise, get the first word/substring that is of numbers
        # house number is typically in the first half of the string
        house_split_list = re.split("[ ,.]", house_num_str)

        if len(house_num_str) >= 20:
            house_split_list = house_split_list[0 : int(len(house_split_list) * 0.65)]


        # filter the elements so that there's no more than 3 alphabets
        # additionally, remove words/elements where there is "st", "nd", "rd" (1st, 2nd, ...)
        for idx in range(0, len(house_split_list)):
            # get only alphabets from the element
            alpha_str = re.sub("[^a-zA-Z]+", "", house_split_list[idx])

            if len(alpha_str) > 3:
                house_split_list[idx] = ""
            elif alpha_str.lower() in ["st", "rd", "nd", "th"]:
                house_split_list[idx] = ""
            else:
                pass


        if house_split_list:
            # create temporary list without empty elements
            non_empty_list = [elem for elem in house_split_list if elem != ""]

            # if there's only 1 element, use that
            if len(house_split_list) == 1:
                house = house_split_list[0]

            elif len(non_empty_list) == 1:
                house = non_empty_list[0]

            else:
                house = ""
                
                # start from the first if the first element is not empty
                if house_split_list[0] != "":
                    house += house_split_list[0]
                    
                    # append to the string until an empty element is found
                    for idx in range(1, len(house_split_list)):
                        if house_split_list[idx] == "":
                            break
                        else:
                            house = house + "(*)" + house_split_list[idx]
                
                else:
                    # find the index of the first occurring non-empty string
                    start_idx = -1

                    for idx in range(0, len(house_split_list)):
                        if house_split_list[idx] == "":
                            continue
                        else:
                            start_idx = idx
                            break
                    
                    
                    # find longest sequence of non-empty strings
                    if start_idx != -1:
                        house_split_list = house_split_list[start_idx : ]

                        house = house_split_list[0]

                        for idx in range(1, len(house_split_list)):
                            if house_split_list[idx] == "":
                                break
                            else:
                                house = house + "(*)" + house_split_list[idx]

                    else:
                        house = "(*)".join(house_split_list).strip()



                # in some cases, words from the address might also get attached
                # iterate through the list in reverse, and remove words
                if "(*)" in house:
                    house_list = house.split("(*)")
                    break_idx = - 1

                    for idx in range(len(house_list) - 1, 0, -1):
                        if len(house_list[idx]) >= 3:
                            # find the index of the element in the list
                            substr_idx = house_num_str.find(house_list[idx], 1)

                            # ignore if the entire element is the original house_num_str
                            if substr_idx + len(house_list[idx]) == len(house_num_str):
                                continue
                            
                            # ignore if the element is some punctuation mark
                            elif substr_idx != -1 and \
                                 house_num_str[substr_idx + len(house_list[idx])] in [',', '.']:
                                continue
                            
                            # set index if current element has no digits, but the previous one does
                            elif not re.search(r'\d+', house_list[idx]) and \
                                 (re.search(r'\d+', house_list[idx-1]) or \
                                  house_list[idx-1].lower() in ["na", "/-"]):
                                break_idx = idx
                                break

                    # merge the list elements up until the index
                    if break_idx != -1:
                        house_list = house_list[0 : break_idx]
                        house = " ".join(house_list)
                    else:
                        house = house.replace("(*)", " ")


    # if there's no numbers in the string, set default value
    if not re.search(r'\d+', house):
        house = "NA"
    else:
        # remove trailing words where there's no numbers
        if " " in house:
            tmp_house_list = house.split(" ")

            for idx in range(len(tmp_house_list)-1, 0, -1):
                # if current element is NA, ignore
                if tmp_house_list[idx].lower() in ["na", "/-"]:
                    continue

                # if current element has no digits but the previous element does, remove current element
                elif not re.search(r'\d+', tmp_house_list[idx]) and \
                     re.search(r'\d+', tmp_house_list[idx-1]) and \
                     len(tmp_house_list[idx]) > 3:
                    tmp_house_list[idx] = ""

                # if the subsequent element is empty, break the loop
                if idx != len(tmp_house_list)-1:
                    if tmp_house_list[idx+1] == "":
                        break


            # remove non-empty elements and join the strings
            tmp_house_list = [elem for elem in tmp_house_list if elem != ""]

            if tmp_house_list:
                house = " ".join(tmp_house_list)
                house.strip()


    return house



def find_best_valid_pincodes(pin_str: str, array_of_pincodes: np.ndarray):
    """
    Find the best match/matching pincodes from the csv files

    Parameters
    ----------
    pin_str : str
        Input string of length 5-6

    array_of_pincodes: np.ndarray
        Array of unique pincodes extracted from the OGD csv file

    Returns
    ----------
    corrected_pin_output : str or list
        Corrected pincode output
        If no match is found, input is returned
        If multiple best matches are found, list of pincodes are returned
    """
    # default output
    corrected_pin_output = pin_str

    mod_pin_str = pin_str

    # boolean flag indicating whether or not to continue search
    cont_search = True


    # if the input string is not of length 6, pad it out using '*'
    if mod_pin_str.isdigit() and len(mod_pin_str) < 6:
        if len(mod_pin_str) == 5:
            mod_pin_str += "*"
        elif len(mod_pin_str) == 4:
            mod_pin_str = f"*{mod_pin_str}*"
        else:
            pass

    
    # check if the modified pin code is valid
    if mod_pin_str.isdigit() and len(mod_pin_str) == 6:
        if indiapins.isvalid(mod_pin_str) or mod_pin_str in array_of_pincodes:
            corrected_pin_output = mod_pin_str
            
            # can stop searching
            cont_search = False



    if cont_search:
        ## if the modified pin has no special characters, and is still showing invalid,
        ## check it against the latest pincode file, and get the closest matching one
        ## 1 - use Jaro-Winkler Similarity; 2 - use Levenshtein Distance
        if '*' not in mod_pin_str:

            # calculate scores between input and all pincodes in the array
            similarity_arr = np.vectorize(lambda x: jellyfish.jaro_winkler_similarity(mod_pin_str, x))\
                                         (array_of_pincodes)
            

            # get the top similar scores
            sim_filter_val = np.max(similarity_arr)

            # get index of elements where the filter is satisfied
            if sim_filter_val == 1.0:
                filt_idx_array = np.where(similarity_arr == sim_filter_val)
            else:
                filt_idx_array = np.where(similarity_arr >= sim_filter_val - 0.1)


            # select the pincodes that satisfied the condition
            array_of_pincodes = array_of_pincodes[filt_idx_array]


            if len(array_of_pincodes) == 1:
                corrected_pin_output = array_of_pincodes.tolist()
            
            elif len(array_of_pincodes) > 1:
                # with the similar matching pincodes, use levenshtein to find the closest matching ones
                # using levenshtein, cause I didn't want to include transposing/swapping
                dist_arr = np.vectorize(lambda x: jellyfish.levenshtein_distance(mod_pin_str, x))\
                                       (array_of_pincodes)

                # get index of elements where the edits are minimal
                filt_idx_arr = np.where(dist_arr <= 2)

                if len(filt_idx_arr) >= 1:
                    # get the corresponding pincode
                    corrected_pin_output = array_of_pincodes[filt_idx_arr].tolist()
                
                else:
                    pass
            
            else:
                pass
        


        ## If the starting or ending character in a pincode is unknow, it could be a subset of a pincode
        ## remove the starting/trailing '*' and check for subsets
        elif (mod_pin_str[0] == "*" or mod_pin_str[-1] == "*") and \
             ('*' not in mod_pin_str[1 : -1]):
            # first, remove the '*' from the ends
            if mod_pin_str[0] == "*":
                mod_pin_str = mod_pin_str[1 : ]
            if mod_pin_str[-1] == "*":
                mod_pin_str = mod_pin_str[0 : -1]

            # before searching for the superset, covert the array to string
            array_of_pincodes = array_of_pincodes.astype(str)

            # go through the array to find the superset pincodes
            array_of_pincodes = array_of_pincodes[np.where(np.char.find(array_of_pincodes, mod_pin_str) != -1)]

            if len(array_of_pincodes) > 0:
                corrected_pin_output = array_of_pincodes.tolist()



        ## else split the string using "*" and find where the numbers exist in the pincode
        else:
            # split the string
            split_num_list = mod_pin_str.split("*")
            split_num_list = [num for num in split_num_list if num.isdigit()]

            # check for subsequence in the pincodes array
            sub_pin_output = np.vectorize(lambda x: check_subsequence(x, split_num_list))\
                                         (array_of_pincodes)

            # get index of pincodes where the condition is satisfied
            pin_index = np.where(sub_pin_output)[0]

            # use the indices to get the potential pincodes
            tmp_pin_arr = array_of_pincodes[pin_index]
            
            if tmp_pin_arr.size != 0:
                corrected_pin_output = tmp_pin_arr.tolist()


    return corrected_pin_output



def get_pincode_from_str(address: str, pincode_dict: dict, min_digits_in_str: int = 5):
    """
    Find the pincode substring

    Parameters
    ----------
    address : str
        Input address string

    pincode_dict : dict
        Dictionary of all pincodes, and their corresponding district and taluk
        
        key = str (pincode)\n
        value = list of [str (district), str (taluk)]

    min_digits_in_str : int
        The minimum number of digits to filter out substrings

    Returns
    ----------
    output_pins : str
        Detected pincode
    """
    # default output
    output_pins = "NA"

    # copy of input address, to be used for validation
    original_address = copy.copy(address)

    # get all pincodes from the dictionary as numpy array
    pincode_array = np.array(list(pincode_dict.keys()))



    ###--- Extraction ---###
    # list to store possible pincode substrings
    extracted_pins = ["NA"]

    # remove all non-alphanumerical characters, and replace the alphabets with '*'
    address = "".join(re.findall(r"[a-zA-Z0-9]+", address))
    address = re.sub(r"[^0-9]", "*", address)

    # if the length of the string is too small, check if there is at least an appropriate number of digits
    if len(address) < 7:
        # get the numbers from the string
        digits = "".join(re.findall(r"[0-9]+", address))

        # depending on the number of numbers, add the substring to the list
        if len(digits) >= min_digits_in_str:
            extracted_pins.append(address)
        else:
            pass
    

    # otherwise, use a sliding window of size 7
    else:
        for idx in range((len(address) - 1), 5, -1):
            # substring from window of size 7
            substring = address[idx - 6 : idx + 1]

            # count the number of digits in the string
            digits = "".join(re.findall(r'[0-9]+', substring))


            # if there is a substring with # digits = 6
            # find the sequence with 6 digits
            # or, add all possible sequences
            if len(digits) == 6:
                if substring[0:6].isdigit():
                    extracted_pins.append(substring[0:6])
                elif substring[1:7].isdigit():
                    extracted_pins.append(substring[1:7])
                else:
                    extracted_pins.append(substring[0:6])
                    extracted_pins.append(substring[1:6])
            
                break
                
            
            # if the number of digits is appropriate, add the substring
            elif len(digits) >= min_digits_in_str:
                # use regex to get sequences of digits
                strip_str = "*".join(re.findall(r"[0-9]+", substring))

                extracted_pins.append(strip_str)
            

            # if the number of digits is too less, skip
            else:
                continue
    


    # if nothing matched, return "NA":
    if len(extracted_pins) == 1:
        output_pins = "NA"
    
    # otherwise, find the valid pincode or the one suited for the input address
    else:
        # list to store the best matching and valid pincodes
        match_pin_list = []
        valid_pin_list = []

        # for each of the extracting pincode substrings, find the best matching pincode
        for pin_str in extracted_pins:
            if pin_str != "NA":
                # find best match
                valid_pins = find_best_valid_pincodes(pin_str, pincode_array)

                # depending on the type of output, add it to the list of pincodes
                if isinstance(valid_pins, str):
                    if valid_pins.isdigit():
                        match_pin_list.append(valid_pins)
                
                elif isinstance(valid_pins, list):
                    match_pin_list += valid_pins

        # remove duplicates
        match_pin_list = list(set(match_pin_list))


        # check if there are any 6-digit pincodes that are valid
        if match_pin_list and sum([1 for pin in match_pin_list if pin.isdigit()]) > 0:
            pin_6digit_list = [pin for pin in match_pin_list if pin.isdigit()]

            # convert to sets for faster lookup
            pincode_set = set(pincode_array)

            # if any valid pincodes, add to the list
            for pin_str in pin_6digit_list:
                if pin_str in pincode_set:
                    valid_pin_list.append(pin_str)
                else:
                    continue
            
        
        # if there are exact matches of valid pincodes, use that as the output
        if valid_pin_list:
            output_pins = list(set(valid_pin_list))
        else:
            output_pins = match_pin_list



    ###--- Verification of pincode ---###
    if output_pins and "NA" not in output_pins:
        ### 1- If there's an exact match of the pincode in the address string, use that
        existing_pincode = ""

        for pin in output_pins:
            if pin != "NA" and pin in address:
                existing_pincode = pin

        if existing_pincode:
            output_pins = existing_pincode
        
        else:
            ### 2- Else, find the pincode that closely matches the words in the address

            # create dictionaries containing district and taluk as keys
            district_dict = {}
            taluk_dict = {}
            state_dict = {}

            # populate the dictionaries with the corresponding states, districts and taluks
            for pin in output_pins:
                if pin.isdigit():
                    regions_list = pincode_dict[pin]

                    # using the areas as keys for the dictionaries, populate the value with the pincodes
                    for tmp_state, tmp_dist, tmp_tal in regions_list:
                        if tmp_state != "NA":
                            if tmp_state in state_dict.keys():
                                state_dict[tmp_state].append(pin)
                            else:
                                state_dict[tmp_state] = [pin]

                        if tmp_dist != "NA":
                            if tmp_dist in district_dict.keys():
                                district_dict[tmp_dist].append(pin)
                            else:
                                district_dict[tmp_dist] = [pin]
                        
                        if tmp_tal != "NA":
                            if tmp_tal in taluk_dict.keys():
                                taluk_dict[tmp_tal].append(pin)
                            else:
                                taluk_dict[tmp_tal] = [pin]
            

            # remove duplicates from the dict values
            for key in state_dict.keys():
                state_dict[key] = list(set(state_dict[key]))

            for key in district_dict.keys():
                district_dict[key] = list(set(district_dict[key]))
            
            for key in taluk_dict.keys():
                taluk_dict[key] = list(set(taluk_dict[key]))



            ### 2a) Using States
                
            # state is very rare in the address. For this, use the last few characters for comparisons
            tmp_add = original_address[-20 : ]

            # for each state, find the closest matching word in the modified string
            state_score_list = get_matching_scores_for_str(list(state_dict.keys()), tmp_add, True)


            if state_score_list:
                # sort by the jaro-winkler score, and select the best district
                state_score_list.sort(reverse = True, key = lambda x: x[1])
                best_state = state_score_list[0][0]

                # in the original address string, replace the matching substring (to not confuse district search)
                original_address = original_address.replace(state_score_list[0][2], "")


                ## filter out the unnecessary keys from the district dictionary
                # get the pincode for the found state string
                best_state_pin = state_dict[best_state]

                # get the keys where the state's pincode is not present
                unwanted_keys = set([key for key, val in district_dict.items() \
                                     if all(pin not in val for pin in best_state_pin)])

                # delete said keys
                for key in unwanted_keys:
                    del district_dict[key]



            ### 2b) Using Districts            
            # for each district, find the closest matching word in the input string
            district_score_list = get_matching_scores_for_str(list(district_dict.keys()), original_address)

            # sort by the jaro-winkler score, and select the best district
            district_score_list.sort(reverse = True, key = lambda x: x[1])
            best_district = district_score_list[0][0]

            # in the original address string, replace the matching substring
            # to not confuse the taluk search
            substr = district_score_list[0][2]

            # find starting index of last occurence
            sub_idx = original_address.rfind(substr)

            # remove the district-matching substring from the string
            if sub_idx != -1:
                original_address = original_address[ : sub_idx] + \
                                   original_address[(sub_idx + len(substr)) : ]


            # in the district dictionary, if there is only 1 pincode, set that as the output
            if len(district_dict[best_district]) == 1:
                output_pins = district_dict[best_district]
            
            else:
                ### 2c) taluk search
                # get the list of pincodes corresponding to the best district
                tmp_pin_list = list(set(district_dict[best_district]))

                # from the dictionary, extract the taluks where the pincodes are in the taluk_dict list
                taluk_list = [key for key, val in taluk_dict.items() \
                              if any(pin in val for pin in tmp_pin_list)]
                
                taluk_list = list(set(taluk_list))


                # for each taluk, find the closest matching word in the input string
                taluk_score_list = get_matching_scores_for_str(taluk_list, original_address)
                # [[taluk, get_word_distances(original_address, taluk)[0][1]] for taluk in taluk_list]
                
                # sort by the jaro-winkler score, and select the best taluk
                taluk_score_list.sort(reverse = True, key = lambda x: x[1])
                best_taluk = taluk_score_list[0][0]


                # use the pincode from the best taluk
                output_pins = list(set(taluk_dict[best_taluk]))



    return output_pins



def find_district_in_address(addr_str: str, pincode: str, pincode_dict : dict):
    """
    Function to find district that closesly matches the address string

    Parameters
    ----------
    addr_str : str
        Address string

    pincode : str
        Detected pincode

    pincode_dict : dict
        Dictionary of pincode and corresponding region list
    
    Returns
    ----------
    district : str
        District string
    """
    district = "NA"
    
    # if pincode is valid, use the district values from that
    if pincode != "NA" and not isinstance(pincode, list):
        # get unique district values corresponding to the pincode
        ditt_list = [elem[1] for elem in pincode_dict[pincode]]
        ditt_list = list(set(ditt_list))

        # get the district with the best similarity score
        ditt_score_list = get_matching_scores_for_str(ditt_list, addr_str)
        ditt_score_list.sort(reverse = True, key = lambda x: x[1])

        # if the jaro-winkler and damerau-levenshtein scores are good, use that
        if ditt_score_list[0][1] > 0.85 and \
           jellyfish.damerau_levenshtein_distance(ditt_score_list[0][0].lower(), \
                                                  ditt_score_list[0][2].lower()) <= 3:
            district = ditt_score_list[0][0]
    

    # use all district values from the dictionary
    if district == "NA":
        # get all district values from the dictionary
        ditt_list = [elem[1] for pin, region_list in pincode_dict.items() for elem in region_list]
        ditt_list = list(set(ditt_list))

        # get the district with the best similarity score
        ditt_score_list = get_matching_scores_for_str(ditt_list, addr_str)
        ditt_score_list.sort(reverse = True, key = lambda x: x[1])

        # # if the jaro-winkler and damerau-levenshtein scores are good, use it
        if ditt_score_list[0][1] > 0.9 and \
           jellyfish.damerau_levenshtein_distance(ditt_score_list[0][0].lower(), \
                                                  ditt_score_list[0][2].lower()) <= 3:
            district = ditt_score_list[0][0]


    # if the above approaches didn't work, just use the
    # first district that corresponds to the pincode, if available
    if district == "NA" and isinstance(pincode, str) and pincode != "NA":
        district = pincode_dict[pincode][0][1]

    
    return district



def parse_address(address_str: str, pincode_dict: dict):
    """
    Given the OCR-generated address string, parse it to get the house number, street address, etc.

    Parameters
    ----------
    address_str : str
        Input address string

    pincode_dict : dict
        Dictionary of all pincodes, and their corresponding district and taluk
        
        key = str (pincode)\n
        value = list of [str (district), str (taluk)]

    Returns
    ----------
    add_dict : dict
        Dictionary containing parsed address
    """
    # default outputs
    pincode = "NA"
    house = "NA"
    


    #####----- 1) Remove Previous Address Detections -----#####
    # for example, in some voter ID, address in native language and address in english are too close
    # and get combined into the same field

    # check if address is multi-line
    address_list = address_str.split(" \n ")

    if len(address_list) > 1:
        max_length = -1

        # address will already be sorted by y-axis (ocr_inference.py)
        # so, use the first element
        num_str = "".join(re.findall(r"\d+", address_list[0]))
        non_num_str = "".join(re.findall(r"[^\d]+", address_list[0]))
        
        # get length of longest sequence of numbers
        num_seq_list = re.findall("[0-9]+", address_list[0])
        if num_seq_list:
            max_length = len(max(num_seq_list, key = len))

        # if 1st element contains more than 6 digits or is very number heavy, remove it
        if ((max_length > 4) or \
            (len(non_num_str) <= 1 and len(num_str) == 6) or \
            ((len(non_num_str) >= 2) and (0.5 <= (len(num_str) / len(address_list[0])) <= 0.9))):
            address_list = address_list[1 : ]
    


    #####----- 2) Remove "Address" keyword from String -----#####
    address_list = remove_address_keyword(address_list)


    # strip the whitespace from the elements in the address list
    # address_list = [elem.strip() for elem in address_list]
    address_list = [correct_spacing_in_string(elem).strip() for elem in address_list if elem not in ["", ":"]]



    #####----- 3) Extract House Number -----#####
    house = get_house_number(address_list)


    # merge the cleaned strings
    address = " ".join(address_list)

    # remove the number from the address string (makes it easier for pincode)
    if house != "NA":
        address = address.replace(house, "", 1)



    #####----- 4) Extract Pincodes -----#####
    # for searching pincodes, use the second half of the address string
    address = address.replace(" /n ", " ")
    tmp_str = address[int(len(address)/2 - 1.5) : ]
    
    # if the number of digits is too less, include the 1-2 characters from the previous substring
    if len("".join(re.findall("\d+", tmp_str))) < 4:
        idx = address.find(tmp_str, 1)

        if idx > 2:
            if address[idx - 1].isdigit() or address[idx - 2].isdigit():
                tmp_str = address[idx - 2 : ]
    

    # update the string for pincode search
    address = tmp_str


    # find the pincode from the string
    pincode_output = get_pincode_from_str(address, pincode_dict, 5)

    # try again if no pincode was found
    if pincode_output == "NA" or pincode_output == ["NA"]:
        pincode_output = get_pincode_from_str(address, pincode_dict, 4)

    # assign the pincodes
    if pincode_output:
        if isinstance(pincode_output, str):
            pincode = pincode_output
        else:
            if len(pincode_output) == 1:
                pincode = pincode_output[0]
            else:
                pincode = pincode_output
    else:
        pincode = "NA"



    #####----- 5) Final Flourish -----#####
    # spaced_address_str = correct_spacing_in_string(address_str)
    address_str = " ".join(address_list)
    street_address = copy.copy(address_str)

    # start the street address from house index
    if house != "NA":
        house_idx = street_address.find(house, 1)
        street_address = street_address[house_idx + len(house) + 1: ]

    # remove special characters
    address_str = re.sub('[^a-zA-Z0-9/\-#.]', " ", address_str)
    street_address = re.sub('[^a-zA-Z0-9/\-#.]', " ", street_address)

    address_str = correct_spacing_in_string(address_str)
    street_address = correct_spacing_in_string(street_address)

    # remove pincode from street address
    if pincode != "NA" and not isinstance(pincode, list):
        substr, jw_score = find_best_match_str_window(street_address, pincode)
        dl_score = jellyfish.damerau_levenshtein_distance(substr, pincode)

        if jw_score > 0.85 and dl_score <= 2:
            index = street_address.rfind(substr)
            street_address = street_address[0 : index]

    # find the district
    district = find_district_in_address(address_str, pincode, pincode_dict)
    

    return house, pincode, address_str, street_address, district
