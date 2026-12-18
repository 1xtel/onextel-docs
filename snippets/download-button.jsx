export const PostmanButton = ({ href, file, label = "Download Postman collection" }) => (
  <div className="not-prose ox-postman-row">
    <a
      className="ox-postman"
      href={href}
      download={file}
      title="Download the file, then in Postman choose Import and select it."
    >
      <img className="ox-postman-logo" src="/images/logos/postman.svg" alt="Postman" width="18" height="18" />
      <span>{label}</span>
    </a>
  </div>
);
