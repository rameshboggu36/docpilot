from .postprocess_helper_functions import find_best_match_str_window

import re
from datetime import datetime
import random
import difflib





def verify_correct_year(year_str: str, dob: bool):
    """
    If required, correct the year string

    Parameters
    ----------
    year_str : str
        Input string of length 4 (just the year digits)
    
    dob : bool
        Flag indicating if it's for date of birth or date of issue

    Returns
    ----------
    corrected_year_str : str
        Corrected year string
    """
    # default output
    corrected_year_str = year_str

    # get current year
    max_year = datetime.now().year

    # if it's for dob, subtract 17 from the max_year (because voter should be at least 18 yrs)
    if dob == True:
        max_year -= 17

    # consider the oldest age applicable to be 60
    if dob == True:
        min_year = max_year - 60
    else:
        min_year = max_year - 75


    # check if the input string falls within the range
    if min_year < int(year_str) <= max_year:
        pass

    # if not, correct it
    else:
        # get range of acceptable years
        accept_years = [str(year) for year in range(min_year, max_year + 1)]


        # flag to continue search
        continue_search = True

        # starting cut-off probability
        cutoff_prob = 0.9

        # continuously search for the closest match until
        # you get a result, or prob is < 0.5
        while continue_search:
            # get closest match
            possible_matches = difflib.get_close_matches(year_str, accept_years,
                                                         1, cutoff_prob)
            
            # decrease the cutoff probability
            cutoff_prob -= 0.05


            # if probability is too low or a match is found, reset the flag
            if cutoff_prob < 0.5 or possible_matches:
                # reset the flag
                continue_search = False

                # store the results (the largest/closest one)
                if possible_matches:
                    corrected_year_str = possible_matches[0]
        
        
    return corrected_year_str



def verify_correct_month(month_str: str):
    """
    If required, correct the month part of the date string

    Parameters
    ----------
    month_str : str
        Input string of length 2 (just the month digits)

    Returns
    ----------
    corrected_month_str : str
        Corrected month string
    """
    # correction dictionary
    match_num_dict = {0: [3, 5, 6, 8, 9],
                      1: [2, 4, 7],
                      2: [1, 7],
                      3: [0, 6, 8, 9],
                      4: [1, 9],
                      5: [0, 6, 8],
                      6: [0, 3, 5, 8, 9],
                      7: [1, 2],
                      8: [0, 3, 5, 6, 9],
                      9: [0, 3, 4, 6, 8]}
    
    # list of valid month strings
    valid_months = ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12"]

    # check if the input string is valid
    if month_str in valid_months:
        corrected_month_str = month_str

    # if not, correct it
    else:
        # split the input string's digits
        tens_digit = int(month_str[0])
        ones_digit = int(month_str[1])


        ## 1) Validate the tens digit
        if tens_digit in [0, 1]:
            pass
        else:
            # get the list of possible matches from the dictionary
            possible_matches = [x for x in match_num_dict[tens_digit] if x <= 1]

            # since there'll be only 1 match, use that
            tens_digit = possible_matches[0]
        


        ## 2) Validate the ones digit
        # need to validate along with the tens digit
            
        # a - 1X months
        if tens_digit == 1:
            if ones_digit in [0, 1, 2]:
                pass
            else:
                # get the list of possible matches from the dictionary
                possible_matches = [x for x in match_num_dict[ones_digit] if x <= 2]

                # if only 1 match, use that
                if len(possible_matches) == 1:
                    ones_digit = possible_matches[0]

                # else, hail mary
                else:
                    ones_digit = random.choice(possible_matches)
        
        # b - 0X months
        else:
            # not much to test if it's between 01-09
            if ones_digit in [1, 2, 3, 4, 5, 6, 7, 8, 9]:
                pass

            # 00 not possible. So, arbitrarily set the correction to 6
            else:
                ones_digit = 6
        

        # join the digits
        corrected_month_str = f"{tens_digit}{ones_digit}"
    

    return corrected_month_str



def verify_correct_day(day_str: str, month: str, leap: bool):
    """
    If required, correct the day part of the date string using a few rules. Some include:
      * 00 is not allowed  
      * February has only up till 28 (29 if leap year)  
      * Other months have only up till 30/31  

    Parameters
    ----------
    day_str : str
        Input string of length 2 (just the day digits)

    month : {"Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"}
        String representing the month

    leap : bool
        Flag indicating if its a leap year or not

    Returns
    ----------
    corrected_day_str : str
        Corrected day string
    """
    # correction dictionary
    match_num_dict = {0: [3, 5, 6, 8, 9],
                      1: [2, 4, 7],
                      2: [1, 7],
                      3: [0, 6, 8, 9],
                      4: [1, 9],
                      5: [0, 6, 8],
                      6: [0, 3, 5, 8, 9],
                      7: [1, 2],
                      8: [0, 3, 5, 6, 9],
                      9: [0, 3, 4, 6, 8]}


    # if valid, just pass that as output
    if (month == "Feb" and leap == True and 1 <= int(day_str) <= 29) or \
       (month == "Feb" and leap == False and 1 <= int(day_str) <= 28) or \
       (month in ["Apr", "Jun", "Sep", "Nov"] and 1 <= int(day_str) <= 30) or \
       (month in ["Jan", "Mar", "May", "Jul", "Aug", "Oct", "Dec"] and \
        1 <= int(day_str) <= 31):
       corrected_day_str = day_str
    

    # otherwise, correct the string
    else:
        # unpack the digits
        tens_digit = int(day_str[0])
        ones_digit = int(day_str[1])


        ## validate the tens digit, and correct accordingly
        if (month == "Feb" and 0 <= tens_digit <= 2) or \
           (month != "Feb" and 0 <= tens_digit <= 3):
            pass
        
        # correction
        else:
            # get the list of possible matching numbers, with different limit for Feb
            if month == "Feb":
                possible_matches = [i for i in match_num_dict[tens_digit] if i <= 2]
            else:
                possible_matches = [i for i in match_num_dict[tens_digit] if i <= 3]

            # correct the tens digit
            if possible_matches != []:
                if len(possible_matches) == 1:
                    tens_digit = possible_matches[0]

                # if there are multiple values in the list
                # its most likely because of '6'/'7'/'8'/'9'
                else:
                    ## cross-check using the ones_digit

                    # X0 till X9, Feb
                    if month == "Feb":
                        # if it's a leap year, then it's unlikely for the date to be 29
                        if leap == True and ones_digit == 9:
                            # if tens digit is originally 7, change it to 1
                            if tens_digit == 7:
                                tens_digit = 1
                            
                            # otherwise, check if there's a '1' and use that
                            else:
                                tens_digit = 1 if 1 in possible_matches else 0
                        
                        else:
                            # hail mary
                            tens_digit = random.choice(possible_matches)

                        
                    # b - X2 till X9
                    elif month != "Feb" and 2 <= ones_digit <= 9:
                        # days go only upto 30/31
                        if 0 in possible_matches:
                            tens_digit = 0
                        
                        # 02-09 or 12-19 or 22-29 - hail mary
                        else:
                            tens_digit = random.choice(possible_matches)
                        

                    # c - X0 till X1
                    elif month != "Feb" and 0 <= ones_digit <= 1:
                        # 00 is not possible
                        if ones_digit == 0:
                            possible_matches = [i for i in possible_matches if i != 0]

                            if possible_matches:
                                # if only 1 valid option, use that
                                if len(possible_matches) == 1:
                                    tens_digit = possible_matches[0]
                                # otherwise, hail mary
                                else:
                                    tens_digit = random.choice(possible_matches)
                    
                        else:
                            # filter 3 out as 31 not possible for these months
                            if month in ["Apr", "Jun", "Sep", "Nov"]:
                                possible_matches = [i for i in possible_matches if i != 3]

                                if possible_matches:
                                    # if only 1 valid option, use that
                                    if len(possible_matches) == 1:
                                        tens_digit = possible_matches[0]
                                    # otherwise, hail mary
                                    else:
                                        tens_digit = random.choice(possible_matches)

                            # 01 or 31 - hail mary for other months
                            else:
                                tens_digit = random.choice(possible_matches)



        ## validate ones digit, and correct accordingly
        if month == "Feb" and leap == True and 0 <= tens_digit <= 2 \
           and 0 <= ones_digit <= 9:
            pass
        
        elif month == "Feb" and leap == False and \
             ((0 <= tens_digit <= 1 and 0 <= ones_digit <= 9) or \
              (tens_digit == 2 and 0 <= ones_digit <= 8)):
            pass
        
        elif month in ["Jan", "Mar", "May", "Jul", "Aug", "Oct", "Dec"] and \
             ((0 <= tens_digit <= 2 and 0 <= ones_digit <= 9) or \
              (tens_digit == 3 and 0 <= ones_digit <= 1)):
            pass

        elif (month in ["Apr", "Jun", "Sep", "Nov"]) and \
             ((0 <= tens_digit <= 2 and 0 <= ones_digit <= 9) or \
              (tens_digit == 3 and ones_digit == 0)):
            pass
        
        # if all checks failed, try correcting it
        else:
            # a - for 3X days
            if tens_digit == 3:
                # get list of possible matches from the dictionary
                possible_matches = match_num_dict[ones_digit]

                # according to the month, get the filtered results
                # these months can go up till 31
                if month in ["Jan", "Mar", "May", "Jul", "Aug", "Oct", "Dec"]:
                    possible_matches = [x for x in possible_matches if x in [0, 1]]

                    if len(possible_matches) == 1:
                        ones_digit = possible_matches[0]

                    else:
                        # hail mary
                        ones_digit = random.choice(possible_matches)
                
                # 30 is the only possible day for these months
                elif month in ["Apr", "Jun", "Sep", "Nov"]:
                    ones_digit = 0


            # b - for 0X days, can only try correcting if "00"
            elif tens_digit == 0 and ones_digit == 0:
                # hail mary
                ones_digit = random.choice([6, 8, 9])

            # 3 - for 2X days, can only correct for 28/29 in Feb Leap year
            elif month == "Feb" and leap == False and \
                 tens_digit == 2 and ones_digit == 9:
                    ones_digit = 8

            # 4 - for 1X days, nothing much can be done
            else:
                pass
    

        # get the (possibly) corrected string
        corrected_day_str = f"{tens_digit}{ones_digit}"


    return corrected_day_str


               
def get_dob_age(input_str: str, recurse_once : bool = False, field_type : str = "NA"):
    """
    Find date or age in the input string

    Parameters
    ----------
    input_str : str
        OCR generated string corresponding to the DOB

    recurse_once : bool (optional, default = False)
        Flag indiciating if the function was called outside or by the same function internally

    field_type : {"NA", "Age", "DOB"} (optional, default = "NA")
        Used only when the function is called from within itself, indicating the type of field

    Returns
    ----------
    date_dict : dict
        Dictionary containing the output strings
        {"dob" : date_string or "NA",
         "age" : age_string or "NA",
         "age_scan_date" : age_date_string or "NA"}
    """
    # output dictionary
    date_dict = {"dob": "NA", "age": "NA", "age_scan_date": "NA"}

    # internal flag to check if correction is required
    recorrect = False

    # default values
    start_idx = -1

    # initially, find the number of digits in the string
    num_str = "".join(re.findall(r"\d+", input_str))


    # keyword substring, to be used in logic block #5
    keyword_substring = ""



    #####----- Corner Case -----#####
    # in low quality images, there can be false detections, like: `C//DOB/Age: 05/02/19738Yrs 4.`
    # in such case, remove the preceding unnecessary characters
    if len(input_str) >= 4 and len(num_str) > 4:
        # check if there's a digit in the last 2 digits.
        # check if the previous 2 characters are digits
        # if not, remove said digits 
        if input_str[-1].isdigit() and not input_str[-2].isdigit() and not input_str[-3].isdigit():
            input_str = input_str[0 : -1]
        elif input_str[-2].isdigit() and not input_str[-3].isdigit() and not input_str[-4].isdigit():
            input_str = input_str[0 : -2]



    # split the input string into 2 strings
    # one containing only the numbers, another containing everything else
    num_str = "".join(re.findall(r"\d+", input_str))
    non_num_str = re.sub(r"\d+", "", input_str).replace(" ", "")



    #####----- Find and Remove the DOB Field Keywords -----#####
    ## determine if the date is a dob or age field
    ## this is required to determine if there is an age scan date

    # list of ideal keys in the dob field
    possible_dob_list = ["DOB", "Date", "Birth", "Date of Birth", "Age",
                         "DOB / Age", "Date of Birth / Age", "Birth/Age",
                         "Age Scanned On", "Age as on", "Age as of"]


    ## check what kind of dob field we are dealing with
    # if this function is called a second time, just check using the flag
    # if not, check which of the values exist

    if field_type == "Age":
        age_flag = True
    elif field_type == "DOB":
        age_flag = False
    else:
        # check if there's any exact match
        exact_match_list = [string for string in possible_dob_list \
                            if string.lower().replace(" ", "") in non_num_str.lower()]


        # in descending order, sort by length of template string (using the longest keyword)
        if exact_match_list:
            exact_match_list.sort(key = lambda x: len(x), reverse = True)
            keyword_substring = exact_match_list[0]

            # set the age flag
            if keyword_substring[0][0] == "A":
                age_flag = True
            else:
                age_flag = False


            # get the start index of the substring in the input string
            tmp_input_str = input_str.replace(" ", "").lower()
            start_idx = tmp_input_str.find(exact_match_list[0].replace(" ", "").lower())

            # compare the numbers before and after the key string (so that false detections don't affect the result)
            num_str_prefix = "".join(re.findall(r"\d+", tmp_input_str[0 : start_idx]))
            num_str_suffix = "".join(re.findall(r"\d+", \
                                                tmp_input_str[(start_idx + len(exact_match_list[0].replace(" ", ""))) : ]))

            # depending on the number of digits, use the longest one
            if len(num_str_prefix) > len(num_str_suffix):
                num_str =  num_str_prefix
            else:
                num_str = num_str_suffix

            # due to tilted images or variations in the voter card, age can sometimes come first
            if (len(num_str_prefix) == 2) and \
               (len(num_str_suffix) in [4, 6, 8]) and \
               age_flag:
                date_dict["age"] = num_str_prefix

            elif (len(num_str_suffix) == 2) and \
                 (len(num_str_prefix) in [4, 6, 8]) and \
                 age_flag:
                date_dict["age"] = num_str_suffix
            


        # if no exact match is found, find the next closest string
        else:
            # before this check, ensure there is some string to compare against
            letter_str = "".join(re.findall(r"[a-zA-Z]+", input_str))

            if len(letter_str) < 2:
                age_flag = False

            else:
                # list to the template and distance
                dob_str_score_list = []


                # see which of the template keywords have a close match
                for template_str in possible_dob_list:
                    # calculate distances
                    extract_str, score = find_best_match_str_window(input_str, template_str)

                    # add the scores to the list
                    dob_str_score_list.append([template_str, score, extract_str])


                # sort the list to get the best string
                dob_str, _, keyword_substring = max(dob_str_score_list, key = lambda x: x[1])

                # set the flag indicating if it's an "Age" field or otherwise
                if dob_str[0].lower() == "a":
                    age_flag = True
                else:
                    age_flag = False

                
                # get the start index of the substring in the input string
                tmp_input_str = input_str.replace(" ", "").lower()
                start_idx = tmp_input_str.find(keyword_substring.replace(" ", "").lower())


                # compare the numbers before and after the key string
                num_str_prefix = "".join(re.findall(r"\d+", tmp_input_str[0 : start_idx]))

                if len(keyword_substring) > 3:
                    num_str_suffix = "".join(re.findall(r"\d+", \
                                                        tmp_input_str[(start_idx + len(keyword_substring.replace(" ", "")) - 3) : ]))
                else:
                    num_str_suffix = "".join(re.findall(r"\d+", \
                                                        tmp_input_str[(start_idx + len(keyword_substring.replace(" ", ""))) : ]))


                # depending on the number of digits, use the longest one
                if len(num_str_prefix) > len(num_str_suffix):
                    num_str =  num_str_prefix
                elif len(num_str_suffix) > len(num_str_prefix):
                    num_str = num_str_suffix
                elif start_idx == -1:
                    pass

                # due to tilted images or variations in the voter card, age can sometimes come first
                if (len(num_str_prefix) == 2) and \
                (len(num_str_suffix) in [4, 6, 8]) and \
                age_flag:
                    date_dict["age"] = num_str_prefix

                elif (len(num_str_suffix) == 2) and \
                    (len(num_str_prefix) in [4, 6, 8]) and \
                    age_flag:
                    date_dict["age"] = num_str_suffix



    #####----- Date Extraction -----#####
    ## check the length of numbers to determine if its valid
    # if the numbers detected are very limited, end the program
    if len(num_str) < 2:
        recorrect = False
        day = "NA"
        month = "NA"
        year = "NA"



    ### 1) Age ###
    elif len(num_str) == 2:
        date_dict["age"] = num_str



    ### 2) Year of Birth ###
    elif len(num_str) in [3,4] and not age_flag:
        date_dict["dob"] = f"xx/xx/{verify_correct_year(num_str, True)}"

    # if 3/4 digits are not present, check again and see that it is "year of birth" (contains 2 "xx")
    elif non_num_str.lower().count("xx") == 2:
        # set input string after the "xx"s
        index = input_str.lower().rfind("xx")
        tmp_input_str = input_str[index + 2 : ]
        num_str = "".join(re.findall(r"\d+", tmp_input_str))

        date_dict["dob"] = f"xx/xx/{verify_correct_year(num_str[0 : 4], True)}"
    


    ### 3) DOB or DOB&Age ###
    elif (len(num_str) >= 6) and age_flag == False:
        day, month, year = "", "", ""

        ## unpack the age if applicable

        # if length 10, age is typically the last 2 digits
        if len(num_str) == 10:
            date_dict["age"] = num_str[8 : 10]

        # (for length 11), check if the last 2 digits is more than 18
        # if not, check using the previous adjacent digits
        elif len(num_str) == 11:
            if int(num_str[9 : 11]) >= 18:
                date_dict["age"] = num_str[9 : 11]
                num_str = num_str[:9]
            else:
                date_dict["age"] = num_str[8 : 11]
                num_str = num_str[:8]


        ## unpack the dates
        
        # for length 6, assume day and month are single digits
        if len(num_str) == 6:
            day = f"0{num_str[0]}"
            month = f"0{num_str[1]}"
            year = num_str[2 : ]

        # for lengths 8/10/11, use the first 8 digits (2 for day, 2 for month, 4 for year)
        elif len(num_str) in [8, 10, 11]:
            day = num_str[0 : 2]
            month = num_str[2 : 4]
            year = num_str[4 : 8]
        
        else:
            # get range of acceptable years
            cur_year = datetime.now().year
            min_year = cur_year - 90

            # if the last 4 digits fall within the acceptable range, extract date from the rear
            if min_year < int(num_str[-4 : ]) <= cur_year:
                # get the year
                year = num_str[-4 : ]

                # update the number string
                num_str = num_str[0 : -4]

                if len(num_str) == 3:
                    # check if there's 2 day digits and 1 month digit
                    if (1 <= int(num_str[0 : 2]) <= 31) and \
                       (1 <= int(num_str[2]) <= 9):
                        day = num_str[0 : 2]
                        month = f"0{num_str[2]}"

                    # check if there's 1 day digit and 2 month digits
                    elif (1 <= int(num_str[0]) <= 3) and \
                         (1 <= int(num_str[1 : 3]) <= 12):
                        day = f"0{num_str[0]}"
                        month = num_str[1 : 3]

                else:
                    # check if it's day-month
                    if (1 <= int(num_str[-4 : -2]) <= 31) and \
                       (1 <= int(num_str[-2 : ]) <= 12):
                        day = num_str[-4 : -2]
                        month = num_str[-2 : ]

                    # check if it's month-day
                    elif (1 <= int(num_str[-2 : ]) <= 31) and \
                         (1 <= int(num_str[-4 : -2]) <= 12):
                        day = num_str[-2 : ]
                        month = num_str[-4 : -2]


            # if not, extract date from the front
            elif 1 <= int(num_str[0 : 2]) <= 31:
                day = num_str[0 : 2]
                month = num_str[2 : 4]
                year = num_str[4 : ]



        # if any of the values were not found, set for recorrection
        if "" in [day, month, year]:
            recorrect = True

        else:
            # correct the year and month if needed
            year = verify_correct_year(year, True)

            if int(month) == 0:
                month = "xx"
            else:
                month = verify_correct_month(month)

            if int(day) == 0:
                day = "xx"
            else:
                # before correcting the day, get the other required fields (month name and leap year)
                leap_flag = True if int(year) % 4 == 0 else False

                month_list = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug",
                            "Sep", "Oct", "Nov", "Dec"]
                
                # correct the day string
                day = verify_correct_day(day, month_list[int(month)-1], leap_flag)
            

            # update the dictionary
            date_dict["dob"] = f"{day}/{month}/{year}"



    ### 4) Age & Scan Date ###

    ## 4a - age scanned date ("Age as of 01.01.2006: 27yrs")
    elif len(num_str) in [10, 11, 18] and age_flag == True:
        # unpack the string
        day = num_str[0 : 2]
        month = num_str[2 : 4]
        year = num_str[4 : 8]
        
        # before extracting the age, remove the previously used digits
        num_str = num_str[8 : ]

        # depending on the remaining length of digits, assign the age
        if len(num_str) == 3:
            age = num_str[1 : ]
        else:
            age = num_str[0 : 2]

        # correct the year and month if needed
        year = verify_correct_year(year, True)
        month = verify_correct_month(month)

        # before correcting the day, get the other required fields (month name and leap year)
        leap_flag = True if int(year) % 4 == 0 else False

        month_list = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug",
                      "Sep", "Oct", "Nov", "Dec"]
        
        # correct the day string
        day = verify_correct_day(day, month_list[int(month)-1], leap_flag)

        # add the results to the dictionary
        date_dict["age"] = age
        date_dict["age_scan_date"] = f"{day}/{month}/{year}"

    
    ## 4b - age scanned date ("Age as of 1.1.2006: 27yrs") or ("Age as of 1.1.06: 27yrs")
    elif (len(num_str) in [4, 6, 8, 14, 15]) and \
         (age_flag == True) and \
         ("1.1." in input_str or "1/1/" in input_str or "1-1-" in input_str or \
          "01.01." in input_str or "01/01/" in input_str or "01-01-" in input_str):
        # set the day and month strings
        day = "01"
        month = "01"

        # depending on the length, get the year string
        if len(num_str) >= 8:
            if "1.1." in input_str or "1/1/" in input_str or "1-1-" in input_str:
                year = num_str[2 : 6]
            else:
                year = num_str[4 : 8]
        else:
            ## with the last 4 digits, it could be either the year, or something like "9518"
            ## with abbrv. year and age
            ## accordingly, set the years/age

            # get range of valid hours
            cur_year = datetime.now().year
            min_year = cur_year - 130

            # if it falls within the valid range, use that as the year
            if min_year < int(num_str[2 : 6]) < cur_year:
                year = num_str[2 : 6]
            # otherwise, use the first two
            else:
                year = num_str[2 : 4]
            

        # set the age date
        date_dict["age_scan_date"] = f"{day}/{month}/{verify_correct_year(year, False)}"


        # remove the previous digits from the number string
        if "xx" in year:
            num_str = num_str.replace(f"11{year[2:]}", " ")
        else:
            num_str = num_str.replace(f"11{year}", " ")


        # ideally, the remainder should be the age
        # corner case: in tilted/varying images, we might've calculated the age previously
        # skip if that's the case
        if date_dict["age"] == "NA" and num_str:
            if num_str.isdigit():
                date_dict["age"] = num_str
            else:
                num_str_split = [num.strip() for num in num_str.split(" ") if num.strip().isdigit()]
                date_dict["age"] = max(num_str_split)


    # if all else fails, set for recorrection
    else:
        recorrect = True



    ### 5) Recorrect ###
    ## try again to see if other modifications work
    
    if (recurse_once == False and num_str != "" and keyword_substring != "") and \
       (recorrect == True):
        # dictionary of matching alphabets and numbers
        match_alpha_num_dict = {'A': 4, 'B': 8, 'C': 6, 'D': 0,
                                'G': 6, 'H': 8, 'I': 1, 'J': 1,
                                'L': 1, 'O': 0, 'Q': 0, 'R': 8,
                                'S': 5, 'T': 1, 'Z': 2, 'a': 8,
                                'b': 6, 'c': 0, 'e': 8, 'g': 9,
                                'i': 1, 'j': 1, 'l': 1, 'o': 0,
                                'q': 0, 's': 5, 'z': 2}
        

        # ensure the ends of the extracted string don't contain any numbers
        if len(keyword_substring) >= 2:
            if keyword_substring[0].isdigit() or keyword_substring[1].isdigit():
               keyword_substring = keyword_substring[2 : ]

            if keyword_substring[-1].isdigit() or keyword_substring[-2].isdigit():
               keyword_substring = keyword_substring[0 : -2]


        # remove the template keyword substring
        mod_input_str = input_str.replace(keyword_substring, "")


        # check if the new string contains the correct length of digits
        new_str_num_len = sum(c.isdigit() for c in mod_input_str)

        if new_str_num_len in [2, 4, 8, 10, 18]:
            pass
        else:
            # try replacing the alphabets with the digits from the dictionary
            new_mod_str = ""

            for char in mod_input_str:
                if char in list(match_alpha_num_dict.keys()):
                    new_mod_str += str(match_alpha_num_dict[char])
                else:
                    new_mod_str += char


            # try this function again
            if age_flag == "True":
                date_dict = get_dob_age(input_str = new_mod_str,
                                        recurse_once = True,
                                        field_type = "Age")
            else:
                date_dict = get_dob_age(input_str = new_mod_str,
                                        recurse_once = True,
                                        field_type = "DOB")



    ### 6) Final Hail Mary ###
                
    if all(value == "NA" for value in date_dict.values()) and num_str:
        # default values
        age = "NA"
        day = "NA"
        month = "NA"
        year = "NA"


        ### 6a - Age
        # check if age is present in the string (typically followed by "yrs" template keyword)
        if "yrs" in input_str.lower():
            # remove unnecessary characters
            tmp_str = re.sub('[^A-Za-z0-9]+', '', input_str)
            tmp_str = tmp_str.lower()

            # get start index of the 'yrs'
            substr_idx = tmp_str.find("yrs")

            # check if the last 2 characters before the substring are numbers
            # (after removing all unnecessary characters, the characters before the keyword should ideally be the age)
            if tmp_str[substr_idx - 1].isdigit() and tmp_str[substr_idx - 2].isdigit():
                # use the last 2 digits as age
                age = tmp_str[substr_idx - 2 : substr_idx]

                # remove these numbers, and update num string
                tmp_str = tmp_str[0 : substr_idx - 2] + tmp_str[substr_idx : ]
                num_str = "".join(re.findall(r"\d+", tmp_str))



        ### 6b) DOB
        # continue check for date of birth
        if len(num_str) > 4 and len(num_str) <= 8:
            # get min and max range of acceptable years
            cur_year = datetime.now().year
            min_year = cur_year - 100

            # if the year is valid, extract the digitis from right to left
            if min_year < int(num_str[-4:]) <= cur_year:
                # set year first
                year = num_str[-4: ]
                num_str = num_str[0:-4]

                ## with the remaining digits, assign the values accordingly
                # with length 1, it'll be difficult to discern whether it is day or month
                # so, set default values
                if len(num_str) == 1:
                    day = "xx"
                    month = "xx"


                # with length 2, if the remainder is greater than "32", we can just split up the digits
                # into month and day. Otherwise, set as unknown
                elif len(num_str) == 2:
                    if int(num_str) >= 32:
                        day = f"0{num_str[0]}"
                        month = f"0{num_str[1]}"
                    
                    else:
                        day = "xx"
                        month = "xx"
                

                # with length 3, need to determine which substring belongs to the day and month
                else:
                    # if the first two digits are valid, consider it as day
                    # assuming month is between 1-12
                    if 1 <= int(num_str[0:2]) <= 31:
                        if 1 <= int(num_str[2:]) <= 12:
                            day = num_str[0:2]

                            if len(num_str[2:]) == 1:
                                month = f"0{num_str[2:]}"
                            else:
                                month = num_str[2:]


                        # instead, if month is between 1-12, consider it as month
                        elif (1 <= int(num_str[1:3]) <= 12) and (int(num_str[0]) != 0):
                            day = f"0{num_str[0]}"
                            month = num_str[1:3]

                        # otherwise, default "xx"
                        else:
                            day = num_str[0:2]
                            month = "xx"
                    

                    # if the last two digits are valid, consider it as month
                    # assuming day is between 1-9
                    elif 1 <= int(num_str[1:3]) <= 12:
                        if 1 <= int(num_str[0]) <= 9:
                            day = f"0{num_str[0]}"
                            month = num_str[1:3]
                        
                        # otherwise, default to "xx"
                        else:
                            day = "xx"
                            month = num_str[1:3]

            
            ## otherwise, extract the digits from left to right
            else:
                ## Day
                # if the starting number is between 0 and 3, extract the digits from left to right
                if 1 <= int(num_str[0:2]) <= 31:
                    # get the day and remove the day digits from the string
                    day = num_str[0 : 2]
                    num_str = num_str[2 : ]

                else:
                    # get the day and remove the day digits from the string
                    day = f"0{num_str[0]}"
                    num_str = num_str[1 : ]
                    
                    # if the day is invalid ('00'), reset the string
                    if int(day) == 0:
                        day = "xx"
                

                ## Month
                # month should be between 01 and 12
                if 1 <= int(num_str[0:2]) <= 12:
                    # get the month and remove the digits from the string
                    month = num_str[0 : 2]
                    num_str = num_str[2 : ]

                else:
                    # get the month and remove the digits from the string
                    month = f"0{num_str[0]}"
                    num_str = num_str[1 : ]

                    # if the month is invalid ('00'), reset the string
                    if month == "00":
                        month = "xx"


                ## Year
                # store the remaining string as year
                year = num_str

                if len(year) < 4:
                    # change the year range into string
                    cur_year = str(cur_year)
                    min_year = str(min_year)

                    # depending on the length and certain conditions,
                    # the year string could be filled with a replaceable character
                    if len(year) == 1:
                        if int(min_year[0]) <= int(year) <= int(cur_year[0]):
                            year = f"{year}xxx"
                        else:
                            year = f"xxx{year}"
                        
                    elif len(year) == 2:
                        if int(min_year[0:2]) <= int(year) <= int(cur_year[0:2]):
                            year = f"{year}xx"
                        elif int(min_year[2:]) <= int(year) <= int(cur_year[2:]):
                            year = f"xx{year}"
                        else:
                            year = f"x{year}x"

                    else:
                        if int(min_year[0:3]) <= int(year) <= int(cur_year[0:3]):
                            year = f"{year}x"
                        else:
                            year = f"x{year}"


        # update the fields
        date_dict["age"] = age
        
        # verify the fields, if applicable
        if year.isdigit():
            year = verify_correct_year(year, True)
        
        if month.isdigit():
            month = verify_correct_month(month)

        if day.isdigit() and month.isdigit() and year.isdigit():
            leap_flag = True if int(year) % 4 == 0 else False

            month_list = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug",
                          "Sep", "Oct", "Nov", "Dec"]
        
            day = verify_correct_day(day, month_list[int(month)-1], leap_flag)
        


        # assign the values
        if day != "NA" and month != "NA" and year != "NA":
            date_dict["dob"] = f"{day}/{month}/{year}"
        
        elif day == month == year == "NA":
            date_dict["dob"] = "NA"

        else:
            if day == "NA":
                day = "xx"

            if month == "NA":
                month = "xx"
            
            if year == "NA":
                year = "xxxx"

            date_dict["dob"] = f"{day}/{month}/{year}"


    return date_dict



def get_issuedate(input_str: str, recurse_once : bool = False):
    """
    Find date (issuedate) in the input string

    Parameters
    ----------
    input_str : str
        OCR generated string corresponding to the issuedate

    recurse_once : bool (optional, default = False)
        Flag indiciating if the function was called outside or by the same function internally

    Returns
    ----------
    date_str : str
        String output of the date in the "DD/MM/YYYY" format
    """
    # default variables
    date_str = "NA"
    day = "NA"
    month = "NA"
    year = "NA"
    mod_input_str = ""
    recorrect = False

    # extract the digits and non-digits from the string
    num_str = "".join(re.findall(r'[\d]+', input_str))
    non_num_str = "".join(re.findall(r'[^\d]+', input_str))


    if len(input_str) >= 4 and num_str != "":
        #####----- Remove "Date" keyword -----#####

        # in low quality images, there'll be false ocr detections
        # in such cases, use either the previous or latter string of numbers
        if "date" in input_str.lower():
            # get starting index of the "date" substring
            idx = input_str.lower().find("date")

            # compare the numbers before and after the key string
            num_str_prefix = "".join(re.findall(r"\d+", input_str[0 : idx]))
            num_str_suffix = "".join(re.findall(r"\d+", input_str[(idx + len("date")) : ]))

            # select the appropriate string
            if len(num_str_prefix) > len(num_str_suffix):
                mod_input_str = input_str[0 : idx]
            else:
                mod_input_str = input_str[idx + len("date") : ]



        # if no match found, find the closest matching substring
        if not mod_input_str:
            best_substr, score = find_best_match_str_window(input_str.lower(), "date")

            # in some cases, if last element is a number, remove it
            if best_substr[-1].isdigit():
                best_substr = best_substr[0 : -1]


            if score >= 0.6:
                # get starting index of the "date"-similar substring
                idx = input_str.lower().find(best_substr)

                # compare the numbers before and after the key string
                num_str_prefix = "".join(re.findall(r"\d+", input_str[0 : idx]))
                num_str_suffix = "".join(re.findall(r"\d+", input_str[(idx + len(best_substr)) : ]))

                # select the appropriate string
                if len(num_str_prefix) > len(num_str_suffix):
                    mod_input_str = input_str[0 : idx]
                else:
                    mod_input_str = input_str[(idx + len(best_substr)) : ]


        # replace the input string with the modified one
        if mod_input_str:
            input_str = mod_input_str
        

        # get the digits string
        num_str = "".join(re.findall(r"\d+", input_str))
        
        # if number of digits is too low, try replacing some of the alphabets
        if len(num_str) <= 6 and len(num_str) / len(input_str) <= 0.67 and len(input_str) < 15:
            match_alpha_num_dict = {'A': 4, 'B': 8, 'C': 6, 'D': 0,
                                    'G': 6, 'H': 8, 'I': 1, 'J': 1,
                                    'L': 1, 'O': 0, 'Q': 0, 'R': 8,
                                    'S': 5, 'T': 1, 'Z': 2, 'a': 8,
                                    'b': 6, 'c': 0, 'e': 8, 'g': 9,
                                    'i': 1, 'j': 1, 'l': 1, 'o': 0,
                                    'q': 0, 's': 5, 'z': 2}
            
            for key, val in match_alpha_num_dict.items():
                if key in input_str:
                    input_str = input_str.replace(key, str(val))

            # get the digits string from the newly modified string
            tmp_num_str = "".join(re.findall(r"\d+", input_str))

            if len(tmp_num_str) <= 10:
                num_str = tmp_num_str

            

        # in cases of length 10, the slash might be wrongly recognised as "1". For this,
        # remove 1s and see if it applies
        if len(num_str) == 10:
            if num_str[2] == num_str[5] == "1" and num_str.count("1") == 2:
                num_str = num_str[0:2] + num_str[3:5] + num_str[6:]


        
        #####----- Extract Issue Date -----#####
                
        # extract the dates from the number string
        if 7 <= len(num_str) <= 11:
            day = "xx"
            month = "xx"
            year = "xxxx"

            
            # calculate range for possible years
            cur_year = datetime.now().year
            min_year = cur_year - 90

            # determine from which direction the numbers should be extracted
            if min_year < int(num_str[-4 : ]) < cur_year:
                # start from right to left
                year = num_str[-4 : ]
                
                # depending on the length, assign the final index
                if len(num_str) == 7:
                    final_index = -7
                else:
                    final_index = -8


                # check if its day/month
                if (1 <= int(num_str[final_index : -6]) <= 31) and \
                   (1 <= int(num_str[-6 : -4]) <= 12):
                    month = num_str[-6 : -4]

                    if final_index == -7:
                        day = f"0{num_str[final_index : -6]}"
                    else:
                        day = num_str[final_index : -6]


                # check if its month/day
                elif final_index in [-7, -8] and \
                     (1 <= int(num_str[final_index : -6]) <= 12) and \
                     (1 <= int(num_str[-6 : -4]) <= 31):
                    month = num_str[final_index : -6]
                    day = num_str[-6 : -4]


                # for length 8, if the last digit is invalid, consider month as having 1 digit
                elif len(num_str) == 8 and \
                     (1 <= int(num_str[0 : 2]) <= 31) and \
                     (12 <= int(num_str[2 : 4])) and \
                     (1 <= int(num_str[2])):
                    day = num_str[0 : 2]
                    month = f"0{num_str[2]}"
                

                # for length 8, if the first digit is invalid, consider day as having 1 digit
                elif len(num_str) == 8 and \
                     (1 <= int(num_str[2 : 4]) <= 12) and \
                     (31 <= int(num_str[0 : 2])) and \
                     (1 <= int(num_str[0])):
                    day = f"0{num_str[0]}"
                    month = num_str[2 : 4]


                # if all else fails, just extract the digits as as
                else:
                    # if first 4 digits are valid, use as day/month
                    if (1 <= int(num_str[0 : 2]) <= 31) and \
                       (1 <= int(num_str[2 :  4]) <= 12):
                        day = num_str[0 : 2]
                        month = num_str[2 : 4]
                    
                    # if 3 digits are valid, use as day/month(1)
                    elif (1 <= int(num_str[-7 : -5]) <= 31) and \
                         (1 <= int(num_str[-5]) <= 12):
                        month = f"0{num_str[-5]}"
                        day = num_str[-7 : -5]
                    
                    # if 2 digits are valid, use as day(1)/month(1)
                    elif (1 <= int(num_str[-6]) <= 31) and \
                         (1 <= int(num_str[-5]) <= 12):
                        month = f"0{num_str[-5]}"
                        day = f"0{num_str[-6]}"


            # start from left to right
            elif (1 <= int(num_str[0 : 2]) <= 31) or \
                 (1 <= int(num_str[0 : 1]) <= 31):
                # check if the first 2/1 digits are valid days
                # also, update the number string
                if 1 <= int(num_str[0 : 2]) <= 31:
                    day = num_str[0 : 2]
                    num_str = num_str[2 : ]
                else:
                    day = f"0{num_str[0 : 1]}"
                    num_str = num_str[1 : ]


                # check if the next 2/1 digits are valid months
                # also, update the number string
                if 1 <= int(num_str[0 : 2]) <= 12:
                    month = num_str[0 : 2]
                    num_str = num_str[2 : ]
                
                elif 1 <= int(num_str[0 : 1]) <= 12:
                    month = f"0{num_str[0 : 1]}"
                    num_str = num_str[1 : ]


                # check the years with the remaining string
                if min_year < int(num_str[0 : 4]) < cur_year:
                    year = num_str[0 : 4]
                else:
                    # if length of remaining number string is less than 4, augment it
                    # for example, if string is "95", then augment it to "1095"
                    if len(num_str) < 4:
                        # get starting digit from the minimum year range
                        year = f"{str(min_year)[0]}"
                        
                        # fill in the remaining digits with 0
                        for _ in range(0, 4 - len(num_str) - 1):
                            year += "0"
                        
                        # add the number string
                        year += num_str
                        
                        # attempt corrections
                        year = verify_correct_year(year, dob = False)

                    else:
                        # create range of years containing only the last 2 digits
                        # like [00, 01, 02, 03, 24, 35, 36, ...., 99]
                        year_range = range(min_year, cur_year + 1)
                        year_range = [int(str(tmp_year)[2:4]) for tmp_year in year_range]

                        # if the first two digits exist in this list range, consider it as year
                        if int(num_str[0 : 2]) in year_range:
                            year = f"{str(min_year)[0]}0{num_str[0 : 2]}"

            
                
            # if the values are still unclear, attempt corrections
            if day == "xx" or month == "xx":
                recorrect = True
            
            elif day != "NA" and month != "NA":
                # make the length of the day/month strings to 2
                if len(day) == 1:
                    day = f"0{day}"
                if len(month) == 1:
                    month = f"0{month}"


            # final corrections, if values exists
            if all(x not in ["NA", "xx", "xxxx", ""] for x in [day, month, year]):
                # correct the year and month if needed
                year = verify_correct_year(year, dob = False)
                month = verify_correct_month(month)

                # before correcting the day, get the other required fields (month name and leap year)
                leap_flag = True if int(year) % 4 == 0 else False

                month_list = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug",
                            "Sep", "Oct", "Nov", "Dec"]
                
                # correct the day string
                day = verify_correct_day(day, month_list[int(month)-1], leap_flag)

                # update the date string
                if len(day) == 1:
                    day = f"0{day}"
                
                if len(month) == 1:
                    month = f"0{month}"
                
                date_str = f"{day}/{month}/{year}"


        
        elif len(num_str) == 6:
            # calculate range of valid years
            cur_year = int(datetime.now().year)
            min_year = int(cur_year) - 90

            # if the last 4 digits are valid years, the remaining 2 would be day/month
            if min_year <= int(num_str[-4 : ]) <= cur_year:
                # if there's no 0 in the first two digits,
                # day(1) / month(1) / year(4)
                if num_str[0] != "0" and num_str[1] != "0":
                    day = f"0{num_str[0]}"
                    month = f"0{num_str[1]}"
                    year = f"{num_str[2 : ]}"
                    date_str = f"{day}/{month}/{year}"

                # if 0 is present, and if first digit is 2 or 3 (so it won't be confused with month)
                # day(2) / month(xx) / year(4)
                elif num_str[0] in ["2", "3"] and num_str[1] == "0":
                    day = f"{num_str[0:2]}"
                    month = "xx"
                    year = f"{num_str[2:]}"
                    date_str = f"{day}/{month}/{year}"

                # try to recorrect
                else:
                    recorrect = True
            

            # if the first 2 digits are valid days, and next 2 digits are valid months, the remaining 2 would be year
            elif 1 <= int(num_str[0:2]) <= 31 and 1 <= int(num_str[2:4]) <= 12:
                day = f"{num_str[0:2]}"
                month = f"{num_str[2:4]}"

                # augment year string to 4 digits (similar to line 1308)
                year = f"{str(min_year)[0]}0{num_str[4 : ]}"
                year = verify_correct_year(year, dob = False)

                date_str = f"{day}/{month}/{year}"
            

            # try to recorrect
            else:
                recorrect = True



        #####----- Recorrect -----#####
        if (recurse_once == False and num_str != "") and \
           (recorrect == True):
            # dictionary of matching alphabets and numbers
            match_alpha_num_dict = {'B': 8, 'C': 6, 'G': 6, 'H': 8,
                                    'I': 1, 'J': 1, 'L': 1, 'O': 0,
                                    'Q': 0, 'R': 8, 'S': 5, 'Z': 2,
                                    'b': 6, 'c': 0, 'g': 9, 'i': 1,
                                    'j': 1, 'l': 1, 'o': 0, 'q': 0,
                                    's': 5, 'z': 2}
            

            # try replacing the alphabets with the digits from the dictionary
            alpha_switched_str = ""

            # if the "date" (or similar) substring was removed, use the modified string
            if not mod_input_str:
                for char in mod_input_str:
                    if char in list(match_alpha_num_dict.keys()):
                        alpha_switched_str += str(match_alpha_num_dict[char])
                    else:
                        alpha_switched_str += char
            
            else:
                for char in input_str:
                    if char in list(match_alpha_num_dict.keys()):
                        alpha_switched_str += str(match_alpha_num_dict[char])
                    else:
                        alpha_switched_str += char

                    
            # try this function again
            date_str = get_issuedate(input_str = alpha_switched_str,
                                     recurse_once = True)



        #####----- Final Check -----#####
        ## if nothing works, just split the results as you normally would
        if date_str == "NA" or (day == month == "xx"):
            # default values
            day = "NA"
            month = "NA"
            year = "NA"

            # check for issue date
            if len(num_str) > 4 and len(num_str) <= 8:

                ## Day
                # if the starting number is between 0 and 3, assume first two digits are day
                if int(num_str[0]) <= 3:
                    # get the day and remove the day digits from the string
                    day = num_str[0 : 2]
                    num_str = num_str[2 : ]

                else:
                    # get the day(1) and remove the day digits from the string
                    day = f"0{num_str[0]}"

                    if num_str[1] != "0":
                        num_str = num_str[1 : ]
                    else:
                        num_str = num_str[2 : ]
                

                ## Month
                # month should be between 01 and 12
                if (int(num_str[0]) == 0 and 1 <= int(num_str[1]) <= 9) or \
                   (int(num_str[0]) == 1 and 0 <= int(num_str[1]) <= 2):
                    # get the month and remove the digits from the string
                    month = num_str[0 : 2]
                    num_str = num_str[2 : ]

                else:
                    # get the month(1) and remove the digits from the string
                    month = f"0{num_str[0]}"

                    if num_str[1] != "0":
                        num_str = num_str[1 : ]
                    else:
                        num_str = num_str[2 : ]


                ## Year
                # store the remaining string as year
                year = num_str
                
                if len(year) < 4:
                    # get min and max range of acceptable years
                    cur_year = datetime.now().year
                    min_year = str(cur_year - 130)
                    cur_year = str(cur_year)

                    # depending on the length and certain conditions,
                    # the year string could be filled with a replaceable character
                    if len(year) == 1:
                        if int(min_year[0]) <= int(year) <= int(cur_year[0]):
                            year = f"{year}xxx"
                        else:
                            year = f"xxx{year}"
                        
                    elif len(year) == 2:
                        if int(min_year[0:2]) <= int(year) <= int(cur_year[0:2]):
                            year = f"{year}xx"
                        elif int(min_year[2:]) <= int(year) <= int(cur_year[2:]):
                            year = f"xx{year}"
                        else:
                            year = f"x{year}x"

                    else:
                        if int(min_year[0:3]) <= int(year) <= int(cur_year[0:3]):
                            year = f"{year}x"
                        else:
                            year = f"x{year}"


                # final check
                if int(day) == 0:
                    day = "xx"
                if int(month) == 0:
                    month = "xx"



        #####----- Store Outputs -----#####       
        if day != "NA" and month != "NA" and year != "NA":
            date_str = f"{day}/{month}/{year}"
        
        elif day == month == year == "NA":
            date_str = "NA"

        else:
            if day == "NA":
                day = "xx"

            if month == "NA":
                month = "xx"
            
            if year == "NA":
                year = "xxxx"

            date_str = f"{day}/{month}/{year}"


    return date_str
