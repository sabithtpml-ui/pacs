window.config = {
  routerBasename: '/viewer',
  showStudyList: true,
  filterQueryParam: false,
  disableServersCache: false,
  servers: {
    dicomWeb: [
      {
        name: 'Orthanc',
        wadoUriRoot: '/orthanc/wado',
        qidoRoot: '/orthanc/dicom-web/',
        wadoRoot: '/orthanc/dicom-web/',
        qidoSupportsIncludeField: true,
        imageRendering: 'wadors',
        thumbnailRendering: 'wadors',
        enableStudyLazyLoad: true,
        supportsFuzzyMatching: true,
      },
    ],
  },
};
console.log('OHIF CONFIG: V2.5');
