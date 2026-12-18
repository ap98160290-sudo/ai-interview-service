import os 
import uuid
import pymupdf


class CVService:
    UPLOAD_DIR="uploads/cvs"
    MAX_FILE_SIZE=10*1024*1024        #10MB

    #VALIDATE PDF:

    @classmethod
    def validate_pdf(
                    cls,
                    filename:str | None,
                    content_type:str | None,
                    file_size:int,
                                 ) -> None:


        """this function validate the pdf by checking
        filename , file size and MIME type
        """
        #check file name :
        if not filename:
            raise ValueError("CV FileName Is Required.")

        if not filename.lower().endswith(".pdf"):
            raise ValueError("Only PDF Files Are Allowed.")


        # check mime text:
        if content_type not in ["application/pdf",
                                "application/octet-stream",
                                ]:
            raise ValueError("Invalid CV File Type. Please Upload A PDF.")


        # check file size:
        if file_size <=0:
            raise ValueError("The Uploaded CV Is Empty")

        if file_size > cls.MAX_FILE_SIZE:
            raise ValueError("CV File Size Cannot Exceed 10MB.")


    @classmethod
    def save_pdf(cls,
                 file_bytes: bytes,
                 original_filename:str,)-> str:

        """This functions makes the directory
        where the uploaded pdf will be saved 
        and generating unique uuid file name """

        os.makedirs(
            cls.UPLOAD_DIR,
            exist_ok=True   #ensures Python does not raise an error if the folder already exists.
        )

        # generate unique filename:

        filename=(f"{uuid.uuid4()}.pdf")

        file_path=os.path.join(cls.UPLOAD_DIR,filename)

        #save_pdf:

        with open(file_path,"wb") as  file:
            file.write(file_bytes)

        return file_path


    #extract text:
    @classmethod
    def extract_text(cls,
                     file_path:str) ->str:

        """extracting the text from the pdf and 
        storing inside a variable named 
        extracted text"""

        text_parts=[]

        try:
            document=pymupdf.open(file_path)

            try:

                for page in document:
                    page_text=page.get_text()

                    if page_text:
                        text_parts.append(page_text)
            finally:
                document.close()


        except Exception as exc:
            print("CV extraction failed:", type(exc).__name__)

            raise ValueError(
                "Unable To Extract Text From Pdf"
            )from exc

        extracted_text="\n".join(text_parts).strip()
        #make sure pdf actually contains text:
        if not extracted_text:
            raise ValueError(
                "No Readable Text Was Found In The Extracted CV PDF"
            )

        return extracted_text


    #process cv :
    @classmethod
    def process_cv(cls,
                   file_bytes:bytes,
                   original_filename:str,
                   content_type:str | None ,

                   ) ->tuple[str,str]:

        """the major class method which uses the 
        above three functions and return the file 
        path and extracted text """

        # validate pdf
        cls.validate_pdf(filename=original_filename,
                         content_type=content_type,
                         file_size=len(file_bytes),
                         )

        #save:
        file_path=cls.save_pdf(file_bytes=file_bytes,
                               original_filename=original_filename,)


        #extract text:
        
        try:

            extracted_text = cls.extract_text(
                file_path
            )

        except Exception:

            # If extraction fails after saving,
            # remove the uploaded file so that we
            # don't leave unusable CV files behind.

            if os.path.exists(file_path):

                os.remove(file_path)

            raise

        return (
            file_path,
            extracted_text
        )