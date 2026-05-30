import jellyfish
import re





def check_subsequence(input_str: str, sub_list: list):
    """
    Given the main string, check if the sequence of substrings in the list exists in the same order
    (not necessarily consecutively)

    Parameters
    ----------
    input_str : str
        Input string

    sub_list : list of str
        List of substrings, to check the existance and order for

    Returns
    ----------
    bool
        True/False if the order of substrings in the list exists in the input string
    """
    # reduce to lower case
    input_str = input_str.lower()

    # starting point
    start_index = 0

    # assuming the list is ordered, iterate from the beginning
    for substr in sub_list:
        # check if the substring exists from the index
        loc = input_str.find(substr.lower(), start_index)

        # break if not a substring
        if loc == -1:
            return False
        
        # else, update the starting position
        start_index = loc + len(substr)
    
    return True



def find_best_match_str_window(input_str: str, target_str: str):
    """
    Given the target word/string, find the best matching substring, and it's score,
    in the input string (sliding window approach; Jaro-Winkler Similarity)

    Parameters
    ----------
    input_str : str
        Input string

    target_str : str
        Word/String to search for

    Returns
    ----------
    best_str : str
        Best matching substring

    score : float
        Jaro-Winkler Similarity
    """
    # list to store substring and distance against target string
    str_list = []

    # for a sliding window approach, need length of window = len(target_str)
    if len(target_str) >= len(input_str):
        window_size = 1
    else:
        window_size = len(target_str)


    # sliding window through the input string
    for i in range(0, len(input_str) - window_size + 1):
        # get the window string
        window_str = input_str[i : i + window_size]

        # calculate jaro-winkler similarity
        sim_score = jellyfish.jaro_winkler_similarity(window_str.lower(), target_str.lower())

        # add the results to the list
        str_list.append([window_str, sim_score])


    # get the maximum of the similarity
    if str_list:
        max_sim_str = max(str_list, key = lambda x: x[1])

        # unpack the value
        best_str, score = max_sim_str
    
    else:
        best_str = "NA"
        score = 0


    return best_str, score



def get_word_distances(input_str: str, target_str: str):
    """
    Given the target word/string, find the best matching substring, and it's index,
    in the input string (split by " "; Jaro-Winkler Similarity and Damerau-Levenshtein Distance)

    Note! It's mainly intended for searching long words like "Address"

    Parameters
    ----------
    input_str : str
        Input string

    target_str : str
        Word/String to search for

    Returns
    ----------
    output_list : list of [str, float, float]
        The list of all words in the string, followed by its score
    """
    # default output
    output_list = []


    # split the input list
    input_str_list = re.split("[\s,]", input_str)


    # filter the list to remove unnecessary values (like digits, special characters, etc.)
    filt_str_list = []

    for word in input_str_list:
        # skip small words
        if len(word) <= 2:
            continue
        
        # skip strings of numbers
        elif word.isdigit() or word.isdecimal():
            continue

        else:
            # skip strings with few alphabets
            tmp_str = "".join([x for x in word if x.isalpha()])
            
            if len(tmp_str) / len(word) >= 0.4:
                filt_str_list.append(word)
            
            else:
                continue

    
    # iterate through the list to find the best matching string/word
    if filt_str_list:
        for word in filt_str_list:
            # calculate jaro-winkler similarity
            diff_ratio = jellyfish.jaro_winkler_similarity(word.lower(), target_str.lower())

            # get damerau-levenshtein distance between the words
            dam_lev_dist = jellyfish.damerau_levenshtein_distance(word.lower(), target_str.lower())

            # add the results to the list
            output_list.append([word, diff_ratio, dam_lev_dist])

    
    # sort the list using the ratio score
    if output_list:
        output_list.sort(reverse = True, key = lambda x: x[1])

   
    return output_list



def correct_spacing_in_string(input_str: str):
    """
    If required, correct the spacing in the input string, using a few rules:
      * Space between lower and upper case alphabets
      * Space trailing special characters if the prefix and suffix characters are
        different (upper vs lower, alpha vs number)
      * Space between number and alphabet
      * Otherwise, skip

    Parameters
    ----------
    input_str : str
        Input string to be cleaned up

    Returns
    ----------
    spaced_string : str
        Spacing problems cleared up, if any
    """
    # string to store cleaned output
    spaced_string = ""


    # iterate through the characters in the input to apply the rules
    for i in range(0, len(input_str)-1):
        # skip the first character
        if i == 0:
            spaced_string += input_str[i]

        # skip the final characters
        elif i == len(input_str) - 2:
            spaced_string += input_str[i : ]
        

        # if previous or current character is a space, skip the correction
        elif input_str[i] == " " or spaced_string[-1] == " ":
            spaced_string += input_str[i]

        # if the previous character was a space, and current character is space or one of
        # the special characters, skip the currect character
        elif spaced_string[-1] == " " and input_str[i] in [" ", "."]:
            continue


        # correction
        else:
            # 1 - space between lower char and upper char
            if spaced_string[-1].isalpha() and spaced_string[-1].islower() and \
               input_str[i].isalpha() and input_str[i].isupper():
                spaced_string += f" {input_str[i]}"
            

            # 2 - space trailing special (and allowed) characters
            elif input_str[i] in [",", ".", "/", "-", ":"]:
                # a - between number and letter
                if (spaced_string[-1].isdigit() and input_str[i+1].isalpha()) or \
                   (spaced_string[-1].isalpha() and input_str[i+1].isdigit()):
                    spaced_string += f" {input_str[i]} "

                # b - between upper/lower case and lower/upper case
                elif (spaced_string[-1].isalpha() and spaced_string[-1].islower() and \
                      input_str[i+1].isalpha() and input_str[i+1].isupper()) or \
                     (spaced_string[-1].isalpha() and spaced_string[-1].isupper() and \
                      input_str[i+1].isalpha() and input_str[i+1].islower()):
                    spaced_string += f"{input_str[i]} "
                
                # skip if a special character is between similar characters
                elif (spaced_string[-1].isalpha() and spaced_string[-1].islower() and \
                      input_str[i+1].isalpha() and input_str[i+1].islower()) or \
                     (spaced_string[-1].isalpha() and spaced_string[-1].isupper() and \
                      input_str[i+1].isalpha() and input_str[i+1].isupper()) or \
                     (spaced_string[-1].isdigit() and input_str[i+1].isdigit()):
                    spaced_string += input_str[i]

                else:
                    spaced_string += input_str[i]
            

            # 3a - space between numbers and alphabets
            elif (spaced_string[-1].isdigit() and input_str[i].isalpha() \
                  and input_str[i+1].isalpha()) or \
                 (spaced_string[-1].isalpha() and input_str[i].isdigit() \
                  and input_str[i+1] in [",", ".", "/", "-"] and \
                  (input_str[i+2] == " " or input_str[i+2].isdigit())):
                # skip if the trailing 2 characters are st, nd, rd (like 1st, 2nd, 3rd)
                if input_str[i : i+2].lower() in ["nd", "rd", "st", "th"]:
                    spaced_string += input_str[i]
                else:
                    spaced_string += f" {input_str[i]}"

            # 3b - space between continuous sequence of letters/numbers
            elif (len(spaced_string) > 1) and \
                 ((spaced_string[-2].isalpha() and spaced_string[-1].isalpha() and \
                   input_str[i].isdigit() and input_str[i+1].isdigit()) or \
                  (spaced_string[-2].isdigit() and spaced_string[-1].isdigit() and \
                   input_str[i].isalpha() and input_str[i+1].isalpha())):
                spaced_string += f" {input_str[i]}"


            # else, just use as is
            else:
                spaced_string += input_str[i]


    # if the string is a number, is too short, or didn't satisfy any of the above conditions, use as is
    if input_str.isdigit() or \
       len(input_str) == 2 or \
       not spaced_string:
        spaced_string = input_str


    return spaced_string



def get_matching_scores_for_str(list_of_str: list, base_str: str, strict_filter: bool = False):
    """
    Function to determine the similarity scores for all the strings w/ base string

    Parameters
    ----------
    list_of_str : list of str
        List of strings to check for

    base_str : str
        Base string to compare against

    strict_filter : bool (optional, default=False)
        Flag to indicate if the word search should be of high caliber (like for states)

    Returns
    ----------
    output_list : list of [str, float, str]
        [matched_str, similarity_score, substr_from_base]
    """
    # default output list
    output_list = []

    for ref_str in list_of_str:
        # check if there's an exact match
        if ref_str.lower() in base_str.lower():
            # find starting index and get the substring
            start_idx = base_str.lower().find(ref_str.lower())
            substr = base_str[start_idx : start_idx + len(ref_str)]

            # add to the list
            output_list.append([ref_str, 1.0, substr])
        

        # if there's no space in the reference string, search word-wise
        elif " " not in ref_str:
            scores_output = get_word_distances(base_str, ref_str)

            if scores_output:
                substr, jw_score, dl_dist = scores_output[0]
            
                if strict_filter:
                    # if strict_filter, use only the highest of similarity scores
                    if jw_score > 0.9 and dl_dist <= 2:
                        output_list.append([ref_str, jw_score, substr])
                else:
                    output_list.append([ref_str, jw_score, substr])
        

        # if there's space in the reference string, search using sliding window
        else:
            substr, score = find_best_match_str_window(base_str, ref_str)

            # find the start index of the substring
            start_idx = base_str.rfind(substr)

            # set a flag to indicate whether or not to continue with string manipulation
            continue_flag = True

            # in the substring, ensure characters from previous word(s) are not included
            while continue_flag and start_idx < len(base_str):

                # end if no match
                if start_idx == -1:
                    continue_flag = False

                # end if the character before the substring is a special character
                elif base_str[start_idx-1] in [" ", "-", ".", "/"]:
                    continue_flag = False
                
                # end if the character before the substring is a number
                elif base_str[start_idx-1].isdigit():
                    continue_flag = False
                
                # if not, shift the starting index by 1 position forward
                else:
                    continue_flag = True
                    start_idx += 1
            

            # remove trailing non-alphabetical characters
            last_idx = len(substr)

            while last_idx > 1 and not substr[last_idx - 1].isalpha():
                if not substr[last_idx - 1].isalpha():
                    substr = substr[0 : last_idx - 1]
                    last_idx -= 1
        

            if strict_filter:
                # calculate damerau-levenshtein distance
                dl_score = jellyfish.damerau_levenshtein_distance(ref_str.lower(), substr.lower())

                if score > 0.9 and dl_score <= 2:
                    output_list.append([ref_str, score, substr])

            else:
                output_list.append([ref_str, score, substr])
    

    return output_list