from .postprocess_helper_functions import get_word_distances
from .postprocess_helper_functions import find_best_match_str_window
from .postprocess_helper_functions import correct_spacing_in_string

import re
import jellyfish



def get_gender(input_str : str):
    """
    Find gender in the ocr string

    Parameters
    ----------
    input_str : str
        OCR generated string corresponding to Gender

    Returns
    ----------
    gender = {"NA", "Male", "Female"}
        Detected gender
    """
    # default output value
    gender = "NA"

    if input_str != "NA":
        #####----- 1.) Using Exact Match -----#####

        # not changing to lower case, because of "female" and "male"
        if ("Female" in input_str) or ("FEMALE" in input_str):
            gender = "Female"
        elif "Male" in input_str:
            gender = "Male"
        

        # if the previous method didn't work, check again with the first capitalized word
        if gender == "NA":
            if "M" in input_str:
                gender = "Male"
            elif "F" in input_str:
                gender = "Female"

        

        #####----- 2.) Closest Matching String -----#####
        ## compare the female/male string using jaro-winkler and levenshtein
        ## but first, remove the "gender"/"sex" keywords before the comparison operation

        if gender == "NA":
            # variable to store the gender string
            word = ""

            # split the input strings
            split_list = re.split("[ :]", input_str)

            # from the list, skip over the "gender" keyword to get the required string
            for elem in split_list:
                if "gender" in elem.lower():
                    continue
                elif jellyfish.jaro_winkler_similarity(elem.lower(), "gender") >= 0.69 and \
                     jellyfish.levenshtein_distance(elem.lower(), "gender") <= 4:
                    continue
                elif elem != "":
                    word = elem
                    break
                else:
                    continue


            # check to see if the start of the gender strings ("f"/"m") is present
            if "f" in word.lower():
                gender = "Female"
            elif "m" in word.lower():
                gender = "Male"
            else:
                # replace the template keywords
                word = word.replace("Sex", "")
                word = word.replace("SEX", "")
                word = word.replace("Gender", "")
                word = word.replace("GENDER", "")

                if word:
                    # check with jaro-winkler similarity
                    female_sim_score = jellyfish.jaro_winkler_similarity(word.lower(), "female")
                    male_sim_score = jellyfish.jaro_winkler_similarity(word.lower(), "male")

                    # assign gender as the one with the highest score, only if they're > 0.5
                    if max(female_sim_score, male_sim_score) >= 0.5:
                        if female_sim_score > male_sim_score:
                            gender = "Female"
                        elif male_sim_score > female_sim_score:
                            gender = "Male"
                    else:
                        gender = "NA"
                
                else:
                    gender = "NA"


    return gender



def get_name(input_str : str, lastname : bool = False):
    """
    Function to extract the voter name/surname and the relation

    1) Remove "name" keyword
        * Replace exact/closest matching word/substring
    2) In Voter's name, sometimes, it'll read as `Elector's Name: xxx`.
       Remove the "electors" keyword from the string
    3) In Surname, Find the type of relation (i.e., Father, Mother, Husband, Guardian)
       * In some cases, it won't be specified or there'll be multiple. Using "Relation" as default
    4) Remove false detection keywords ("EPIC", ...)

    Parameters
    ----------
    input_str : str
        OCR inferred text in the name/surname field

    lastname : bool (optional, default = False)
        Flag indicating if this function is for voter name or surname

    Returns
    ----------
    name : str
        Name extracted from the input

    relation : {"NA", "Father", "Husband", "Mother", "Relation"}
        If lastname, return the type of relation
    """
    # default variables
    name = "NA"
    relation = "NA"

    # remove unnecessary characters
    input_str = re.sub(r"[^a-zA-Z0-9@.'-()/\s]+", '', input_str)
    input_str = input_str.strip()



    #####----- 1) Removing "name" keyword -----#####

    if "Name" in input_str:
        input_str = input_str.replace("Name", " ")
    elif "name" in input_str:
        input_str = input_str.replace("name", " ")
    elif "NAME" in input_str:
        input_str = input_str.replace("NAME", " ")
    else:
        # if no exact match is found, try the similarity approach
        
        # if whitespace, use the word similarity search
        if " " in input_str:
            # find the word closely matching to "name"
            name_match_results = get_word_distances(input_str, "Name")
            
            # filter the results so that similarity >= 0.675 and edit distance <= 5
            name_match_results = [elem for elem in name_match_results \
                                  if (elem[1] >= 0.675) and (elem[2] <= 5)]
            
            if name_match_results:
                name_match = name_match_results[0][0]
            else:
                name_match = ""


        # if no whitespace, use the substring similarity search
        else:
            # find the substring closely matching to "name"
            name_match, score = find_best_match_str_window(input_str, "name")

            # check if the best match has similarity >= 0.7 
            if (score < 0.7) or (len(name_match) < 3):
                name_match = ""


        # replace the keyword in the input
        if name_match:
            input_str = input_str.replace(name_match, " ")



    #####----- 2) Remove "Elector" keyword from Voter Name -----#####
    if lastname == False:
        # if exact match is present, remove it
        if "electors" in input_str.lower():
            # find index of the key value
            key_idx = input_str.lower().find("electors")

            # using the index, remove the substring
            name = input_str[ : key_idx] + input_str[(key_idx + 8) : ]
            name = name.strip()


        elif "elector's" in input_str.lower():
            # find index of the key value
            key_idx = input_str.lower().find("elector's")

            # using the index, remove the substring
            name = input_str[ : key_idx] + input_str[(key_idx + 9) : ]
            name = name.strip()


        # if no exact match, use the similarity approach
        else:
            if input_str and input_str != "NA" and len(input_str.strip()) > 2:
                # if whitespace present, use the word similarity search
                if " " in input_str:
                    # find the word closely matching to "elector"
                    key_match_results = get_word_distances(input_str, "Elector's")

                    # filter the results so that similarity >= 0.675 and edit distance <= 5
                    key_match_results = [elem for elem in key_match_results \
                                          if (elem[1] >= 0.65) and (elem[2] <= 10)]
                    
                    if key_match_results:
                        key_match = key_match_results[0][0]
                    else:
                        key_match = ""
                

                # if no whitespace, use the substring similarity search
                else:
                    # find the substring closely matching to "electors"
                    key_match, score = find_best_match_str_window(input_str, "Elector's")

                    # if highest similarity is less than 0.7, ignore
                    if score < 0.7:
                        key_match = ""


                # remove the closest matching keyword to get the name
                if len(key_match) > 3:
                    # get index of the key value
                    key_idx = input_str.find(key_match)

                    # remove the keyword string
                    if (key_match.strip() != input_str.strip()) and (key_idx >= 0):
                        name = input_str[ : key_idx] + \
                               input_str[(key_idx + len(key_match)) : ]
                        name = name.strip()
                    else:
                        name = input_str.strip()
                
                else:
                    name = input_str.strip()



    #####----- 3) Find and Remove the Relation Keyword from Surname -----#####
    else:
        # list of possible relations found in voter card
        possible_key_lists = ["Father's", "Husband's", "Relation's", "Mother's", "Legal Guardian"]

        # default index for the relation
        key_idx = -1


        ## when "Father's/Mother's/Husband's" keyword is used, with multiple at the same time,
        ## use default "Relation", and remove the respective keyword(s)
        if (1 <= input_str.count("/") <= 3) and (len(input_str) >= 25):
            relation = "Relation"

            # split the input string by space or "/"
            name_split_words = re.split("[/\s]", input_str)

            # iterating through each word, find the closest match against the keywords, and replace it
            for idx in range(0, len(name_split_words)):
                # calculate the similarity against the keywords
                father_sim = jellyfish.jaro_winkler_similarity(name_split_words[idx].lower(), "father")
                mother_sim = jellyfish.jaro_winkler_similarity(name_split_words[idx].lower(), "mother")
                husband_sim = jellyfish.jaro_winkler_similarity(name_split_words[idx].lower(), "husband")

                # skip if the similarity is too low
                if max(father_sim, mother_sim, husband_sim) < 0.725:
                    continue
                
                # otherwise, replace accordingly
                else:
                    name_split_words[idx] = ""


            # join the modified list of words
            name = " ".join(name_split_words)
            name = name.strip()



        # otherwise, find the exact/closest match
        else:
            # get ending index of any of the above relations key
            for rel_type in possible_key_lists:
                if rel_type.lower() in input_str.lower():
                    # start index
                    key_idx = input_str.lower().find(rel_type.lower())

                    # add relation
                    relation = rel_type

                    break
        

            # if exact match found, extract the name from that
            if key_idx != -1:
                name = input_str[ : key_idx] + input_str[(key_idx + len(relation)) : ]
                name = name.strip()

            # if no exact match, use the similarity approach
            elif input_str and input_str != "NA" and len(input_str.strip()) > 2 \
                 and relation == "NA":
                # find the closest matching key field
                max_sim = -1
                key_word = ""

                for rel_type in possible_key_lists:
                    # get similarity scores
                    key_elem = get_word_distances(input_str, rel_type)[0]

                    # check if greater similarity scores, whilst checking that
                    # similarity > 0.7 and edit distance < 6
                    if (key_elem[1] > max_sim) and (key_elem[1] >= 0.7) and (key_elem[2] <= 6):
                        max_sim = key_elem[1]
                        key_word = key_elem[0]
                        relation = rel_type

            
                # find the index and get the name
                # also ensure that the entire string is not removed
                if key_word != input_str:
                    # find index of keyword substring
                    key_idx = input_str.find(key_word)

                    # get name by skipping the substring
                    name = input_str[ : key_idx] + input_str[(key_idx + len(key_word)) : ]
                    name = name.strip()
                
                else:
                    name = input_str.strip()



    #####----- 4) Final Cleanup -----#####

    # remove the trailing 's' in the relation value
    if (relation != "NA") and ("'" in relation):
        relation = relation[0 : -2]

    
    if name and name != "NA":
        # correct the spacing issue in the name sequence
        name = correct_spacing_in_string(name)

        # remove false detection words (like EPIC)
        false_det_words = ["Na Ine", "WEPIC", "EPIC", "JWJAE", "Quwg",
                           "Quwn", "LhIb", "PIC", "EPI", "EPIO", "FPIC",
                           "FPIO", "PIO", "Lhlb", "Quwi", "Nanx", "HAIAE",
                           "alde", "Ns ne", "Nane", "EPT", "HEPIC", "MEPIC"]
        
        for word in false_det_words:
            if f" {word} " in name:
                name = name.replace(f" {word} ", "")
            elif f"{word} " in name:
                name = name.replace(f"{word} ", "")
            elif f" {word}" in name:
                name = name.replace(f" {word}", "")
            else:
                pass

        
        # clean up any non-alphabetical characters in the start/end of the string
        while (not name[-1].isalpha()) and (name[-1] not in [')', '.']):
            if (not name[-1].isalpha()) and (name[-1] not in [')', '.']):
                name = name[0 : -1]

        while (not name[0].isalpha()) and (name[0] != '('):
            if (not name[0].isalpha()) and (name[0] != '('):
                name = name[1 : ]


    else:
        name = "NA"


    # in the lastname field, if no relation was found, just use a default "Relation"
    if lastname == True and relation == "NA":
        relation = "Relation"



    return name, relation



def get_id(input_str : str, recorrect : bool = False):
    """
    Function to extract IDs of length 10/16

    Parameters
    ----------
    input_str : str
        Input string corresponding to the ID field

    recorrect : bool (optional, default = False)
        Boolean flag indicating whether to call this function again
    
    Returns
    ----------
    id_str : str
        Possibly corrected ID string
    """
    # correction dictionary
    match_alpha_num = {"A": "4", "B": "8", "C": "0", "D": "0",
                       "E": "3", "G": "6", "I": "1", "J": "1",
                        "L": "1", "O": "0", "Q": "0", "R": "8",
                        "S": "5", "T": "7", "U": "0", "Z": "2"}

    match_num_alpha = {"0": "O", "1": "I", "2": "Z", "3": "B", "4": "A",
                        "5": "S", "6": "G", "7": "T", "8": "B", "9": "G"}
    

    # default output string
    id_str = input_str


    ## corner case: false detections present
    # remove special characters
    input_str = re.sub("[-.:#$*\s]", "", input_str)

    # some false detections
    wrong_det_list = ["EPICNO", "EPCNN"]

    # if there's any word in the input string, remove them
    for word in wrong_det_list:
        if word in input_str:
            input_str = input_str.replace(word, "")
            id_str = input_str



    if len(id_str) < 10:
        pass
    

    elif len(id_str) == 10:
        # split the strings by 3:7
        first_3_chars = id_str[0 : 3]
        last_7_chars = id_str[3 : ]

        # in the first 3 characters, correct if there's any digits
        first_3_chars = "".join([match_num_alpha[i] \
                                 if i in list(match_num_alpha.keys()) else i \
                                 for i in first_3_chars])
        
        # in the last 7 characters, correct if there's any alphabets
        last_7_chars = "".join([match_alpha_num[i] \
                                if i in list(match_alpha_num.keys()) else i \
                                for i in last_7_chars])
        
        id_str = first_3_chars + last_7_chars
    

    elif 15 <= len(id_str) <= 16:
        # split id string into 4 parts
        id_0, id_1, id_2, id_3 = "", "", "", ""

        # split the string from right to left
        if input_str[-7] in ["1", "/"] and \
           input_str[-11] in ["1", "/"] and \
           input_str[-14] in ["1", "/"]:
            id_3 = input_str[-6 : ]
            id_2 = input_str[-10 : -7]
            id_1 = input_str[-13 : -11]
            id_0 = input_str[0 : -14]

        # split the string from left to right
        elif input_str[2] in ["1", "/"] and \
             input_str[5] in ["1", "/"] and \
             input_str[9] in ["1", "/"]:
             id_0 = input_str[0 : 2]
             id_1 = input_str[3 : 5]
             id_2 = input_str[6 : 9]
             id_3 = input_str[10 : 15]
        

        # if the strings are split correctly, correct them if required
        # only first 2 characters should be alphabets
        if "" not in [id_0, id_1, id_2, id_3]:
            id_0 = "".join([match_num_alpha[i] \
                            if i in list(match_num_alpha.keys()) else i \
                            for i in id_0])
            
            id_1 = "".join([match_alpha_num[i] \
                            if i in list(match_alpha_num.keys()) else i \
                            for i in id_1])
            
            id_2 = "".join([match_alpha_num[i] \
                            if i in list(match_alpha_num.keys()) else i \
                            for i in id_2])
            
            id_3 = "".join([match_alpha_num[i] \
                            if i in list(match_alpha_num.keys()) else i \
                            for i in id_3])
        
            
            # combine the strings
            id_str = f"{id_0}/{id_1}/{id_2}/{id_3}"
    

    else:
        if recorrect == False:
            id_str = get_id(input_str, True)


    return id_str
